"""Integration with PostgreSQL: migrations, locks, readiness and the API."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from threading import Thread
from time import monotonic, sleep

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select, text, update

from app.auth.principal import Principal, Role
from app.contract import (
    Analysis,
    ClassMetadata,
    JobState,
    Publication,
    PublicationMode,
    PublicationStatus,
    Result,
    ReviewChanges,
)
from app.db import make_engine, metadata
from app.db.migrate import ALEMBIC_INI
from app.db.tables import classes, jobs, result_versions, results
from app.jobs import (
    PostgresJobStore,
    ResultAlreadyPublishedError,
    ResultVersionConflictError,
)
from app.main import create_app
from tests.conftest import SETTINGS, _create_database, auth, load_fixture
from tests.test_routes import submit


def class_metadata() -> ClassMetadata:
    return ClassMetadata.model_validate(load_fixture("valid/class-metadata.json"))


def test_migrations_match_the_tables(pg):
    with pg.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), metadata)

    assert differences == []


def test_claim_skips_jobs_locked_by_another_worker(pg):
    store = PostgresJobStore(pg)
    first = store.create_class(class_metadata(), "demo-teacher")
    second = store.create_class(class_metadata(), "demo-teacher")

    with pg.begin() as other_worker:
        other_worker.execute(
            select(jobs.c.job_id).where(jobs.c.job_id == first.job_id).with_for_update()
        )
        claimed = store.claim_next()

    assert claimed.job_id == second.job_id
    assert store.get_job(first.job_id).state is JobState.QUEUED


def test_participants_keep_their_order_and_roles(pg):
    store = PostgresJobStore(pg)
    stored = store.create_class(class_metadata(), "demo-teacher")

    assert store.get_class(stored.class_id).metadata == class_metadata()


def test_ready_with_the_database(pg):
    client = TestClient(create_app(SETTINGS, engine=pg))

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "dependencies": {"database": "ok"}}


def test_ready_without_the_database_names_it_without_the_url():
    engine = make_engine("postgresql+psycopg://secret-user:secret-pass@127.0.0.1:1/nowhere")
    client = TestClient(create_app(SETTINGS, engine=engine))

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "dependencies": {"database": "unavailable"}}
    assert "secret" not in response.text


def test_submitted_class_is_followed_and_read_from_postgres(pg, audio_storage, probe):
    store = PostgresJobStore(pg)
    client = TestClient(
        create_app(SETTINGS, store=store, engine=pg, storage=audio_storage, probe=probe)
    )

    accepted = submit(client, load_fixture("valid/class-metadata.json"), headers=auth()).json()
    job = client.get(f"/v1/jobs/{accepted['job_id']}", headers=auth("demo-student", "student"))
    claimed = store.claim_next()
    result = Result.model_validate(
        {**load_fixture("valid/result-draft.json"), "class_id": accepted["class_id"]}
    )
    store.complete(claimed.job_id, result)
    read = client.get(f"/v1/classes/{accepted['class_id']}/result", headers=auth())

    assert accepted["state"] == "queued"
    assert job.json()["state"] == "queued"
    assert read.status_code == 200
    assert Result.model_validate(read.json()) == result


# --- Versions of a result (add-review-and-publication) ----------------------------------------

AT = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def finished(store: PostgresJobStore) -> Result:
    stored = store.create_class(class_metadata(), "demo-teacher")
    job = store.claim_next()
    result = Result.model_validate(
        {**load_fixture("valid/result-draft.json"), "class_id": stored.class_id}
    )
    store.complete(job.job_id, result)
    return result


def analysis(summary: str) -> ReviewChanges:
    return ReviewChanges(analysis=Analysis(general_summary=summary, items=[]))


def race(pg, class_id: str, *operations: Callable[[], object]) -> list[object]:
    """Run the operations at once, all waiting on the header lock until it is released."""
    outcomes: list[object] = [None] * len(operations)

    def run(index: int, operation: Callable[[], object]) -> None:
        try:
            outcomes[index] = operation()
        except Exception as error:  # the outcome under test
            outcomes[index] = error

    with pg.begin() as holder:
        holder.execute(select(results).where(results.c.class_id == class_id).with_for_update())
        threads = [
            Thread(target=run, args=(index, operation))
            for index, operation in enumerate(operations)
        ]
        for thread in threads:
            thread.start()
        _wait_for_lock_waiters(pg, len(operations))
    for thread in threads:
        thread.join(timeout=10)
    return outcomes


def _wait_for_lock_waiters(pg, count: int) -> None:
    query = text(
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )
    deadline = monotonic() + 10
    while monotonic() < deadline:
        with pg.connect() as connection:
            if connection.execute(query).scalar_one() >= count:
                return
        sleep(0.01)
    raise AssertionError("The operations never waited on the header lock")


def test_two_corrections_from_the_same_version_keep_one(pg):
    store = PostgresJobStore(pg)
    draft = finished(store)

    outcomes = race(
        pg,
        draft.class_id,
        lambda: store.review(draft.class_id, 1, analysis("Primera"), "demo-teacher", AT),
        lambda: store.review(draft.class_id, 1, analysis("Segunda"), "other-teacher", AT),
    )

    saved = [outcome for outcome in outcomes if isinstance(outcome, Result)]
    conflicts = [o for o in outcomes if isinstance(o, ResultVersionConflictError)]
    assert (len(saved), len(conflicts)) == (1, 1)
    assert store.get_result(draft.class_id) == saved[0]
    assert saved[0].result_version == 2


def test_a_correction_and_an_approval_at_once_leave_one_winner(pg):
    store = PostgresJobStore(pg)
    draft = finished(store)

    reviewed, approved = race(
        pg,
        draft.class_id,
        lambda: store.review(draft.class_id, 1, analysis("Corregido"), "demo-teacher", AT),
        lambda: store.approve(draft.class_id, 1, AT),
    )

    current = store.get_result(draft.class_id)
    if isinstance(reviewed, Result):
        # The correction won: the approval of version 1 is stale and publishes nothing.
        assert isinstance(approved, ResultVersionConflictError)
        assert current == reviewed
        assert current.publication.status is PublicationStatus.UNPUBLISHED
    else:
        # The approval won: the result is closed and the correction creates no version.
        assert isinstance(reviewed, ResultAlreadyPublishedError)
        assert isinstance(approved, Publication)
        assert current.result_version == 1
        assert current.publication == approved


def test_versions_keep_the_ai_original_and_who_corrected(pg):
    store = PostgresJobStore(pg)
    draft = finished(store)
    store.review(draft.class_id, 1, analysis("Corregido"), "demo-teacher", AT)

    with pg.connect() as connection:
        rows = connection.execute(
            select(result_versions)
            .where(result_versions.c.class_id == draft.class_id)
            .order_by(result_versions.c.result_version)
        ).all()

    assert [(row.result_version, row.origin, row.created_by) for row in rows] == [
        (1, "ai", None),
        (2, "teacher", "demo-teacher"),
    ]
    assert Analysis.model_validate(rows[0].analysis) == draft.analysis
    assert rows[1].created_at == AT


DUE = datetime(2026, 12, 11, 10, 0, tzinfo=UTC)
"""Review deadline of the result-draft fixture."""


def test_the_class_list_follows_the_submission_time_in_one_query(pg):
    store = PostgresJobStore(pg)
    stored = [store.create_class(class_metadata(), "demo-teacher") for _ in range(3)]
    submitted_at = [datetime(2026, 12, day, 9, tzinfo=UTC) for day in (9, 11, 10)]
    with pg.begin() as connection:
        for one, when in zip(stored, submitted_at, strict=True):
            connection.execute(
                update(classes).where(classes.c.class_id == one.class_id).values(created_at=when)
            )
    job = store.claim_next()
    draft = {**load_fixture("valid/result-draft.json"), "class_id": stored[0].class_id}
    store.complete(job.job_id, Result.model_validate(draft))
    statements = []

    def count(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(pg, "before_cursor_execute", count)
    try:
        summaries = store.list_classes(Principal("demo-teacher", Role.TEACHER))
    finally:
        event.remove(pg, "before_cursor_execute", count)

    assert [s.class_id for s in summaries] == [stored[i].class_id for i in (1, 2, 0)]
    assert [s.submitted_at for s in summaries] == sorted(submitted_at, reverse=True)
    assert summaries[2].result_version == 1
    assert len(statements) == 1


def test_maintenance_skips_a_result_an_approval_holds(pg):
    store = PostgresJobStore(pg)
    draft = finished(store)

    with pg.begin() as approval:
        # The approval holds the header: maintenance skips it instead of waiting.
        approval.execute(
            select(results).where(results.c.class_id == draft.class_id).with_for_update()
        )
        assert store.publish_due(DUE) == 0
    approved = store.approve(draft.class_id, 1, DUE)

    # The next cycle finds it published by the teacher and publishes nothing.
    assert store.publish_due(DUE + timedelta(minutes=1)) == 0
    assert approved.mode is PublicationMode.TEACHER_APPROVED
    assert store.get_result(draft.class_id).publication == approved


def test_an_approval_waiting_on_maintenance_receives_its_publication(pg):
    store = PostgresJobStore(pg)
    draft = finished(store)
    outcome: list[object] = []

    def approve() -> None:
        try:
            outcome.append(store.approve(draft.class_id, 1, DUE + timedelta(seconds=1)))
        except Exception as error:  # the outcome under test
            outcome.append(error)

    with pg.begin() as maintenance:
        # Maintenance publishes first and holds the header until it commits.
        assert store._publish_next_due(maintenance, DUE)
        thread = Thread(target=approve)
        thread.start()
        _wait_for_lock_waiters(pg, 1)
    thread.join(timeout=10)

    current = store.get_result(draft.class_id)
    assert outcome == [current.publication]
    assert current.publication.mode is PublicationMode.AUTOMATIC
    assert current.publication.published_at == DUE
    with pg.connect() as connection:
        job_states = connection.execute(
            select(jobs.c.state).where(jobs.c.class_id == draft.class_id)
        ).all()
    assert job_states == [(JobState.PUBLISHED.value,)]


# --- Migration 0004 ---------------------------------------------------------------------------


@pytest.fixture
def migration_url(pg_engine) -> Iterator[str]:
    """An empty database of its own, so going up and down does not touch the shared one."""
    url = pg_engine.url.set(database=f"{pg_engine.url.database}_migration")
    rendered = url.render_as_string(hide_password=False)
    _drop_database(url)
    _create_database(rendered)
    yield rendered
    _drop_database(url)


def _drop_database(url) -> None:
    server = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with server.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
    server.dispose()


def _alembic(url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    config.attributes["configure_logger"] = False
    return config


def test_migration_0004_moves_results_to_version_1_and_back(migration_url):
    config = _alembic(migration_url)
    command.upgrade(config, "0003")
    published = Result.model_validate(
        {
            **load_fixture("valid/result-draft.json"),
            "class_id": "class-published",
            "publication": {
                "status": "published",
                "result_version": 1,
                "published_at": "2026-12-11T09:00:00Z",
                "mode": "automatic",
            },
        }
    )
    draft = Result.model_validate(
        {**load_fixture("valid/result-draft.json"), "class_id": "class-draft"}
    )
    engine = make_engine(migration_url)
    try:
        with engine.begin() as connection:
            for result in (draft, published):
                _insert_v3_result(connection, result)

        command.upgrade(config, "0004")
        store = PostgresJobStore(engine)
        assert store.get_result("class-draft") == draft
        assert store.get_result("class-published") == published
        with engine.connect() as connection:
            origins = connection.execute(select(result_versions.c.origin)).scalars().all()
        assert origins == ["ai", "ai"]

        command.downgrade(config, "0003")
        with engine.connect() as connection:
            bodies = connection.execute(
                text("SELECT body FROM results ORDER BY class_id")
            ).scalars()
            assert [Result.model_validate(body) for body in bodies] == [draft, published]
    finally:
        engine.dispose()


def _insert_v3_result(connection, result: Result) -> None:
    """A class with its result as migration 0003 left it: the whole Result in `body`."""
    connection.execute(
        text(
            "INSERT INTO classes (class_id, external_class_id, participant_count, "
            "consent_reference, submitted_by) VALUES (:id, 'demo', 1, 'consent', 'demo-teacher')"
        ),
        {"id": result.class_id},
    )
    connection.execute(
        text(
            "INSERT INTO jobs (job_id, class_id, state, attempt) "
            "VALUES (:job, :id, 'ready_for_review', 1)"
        ),
        {"job": f"job-{result.class_id}", "id": result.class_id},
    )
    connection.execute(
        text(
            "INSERT INTO results (class_id, result_version, body) "
            "VALUES (:id, :version, CAST(:body AS jsonb))"
        ),
        {
            "id": result.class_id,
            "version": result.result_version,
            "body": result.model_dump_json(),
        },
    )
