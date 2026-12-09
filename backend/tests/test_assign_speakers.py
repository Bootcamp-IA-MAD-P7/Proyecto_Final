from app.contract import Transcript
from app.inference import Phrase, Turn, Word, assign_speakers


def phrase(*words: tuple[str, int, int]) -> Phrase:
    return Phrase(words=[Word(text=text, start_ms=start, end_ms=end) for text, start, end in words])


def transcript(*phrases: Phrase, turns: list[Turn]) -> Transcript:
    return assign_speakers(list(phrases), turns)


def test_two_speakers_taking_turns() -> None:
    result = transcript(
        phrase(("uno", 0, 500), ("dos", 500, 1000)),
        phrase(("tres", 1500, 2000)),
        turns=[Turn(0, 1000, "voice-a"), Turn(1500, 2000, "voice-b")],
    )

    assert [speaker.speaker_id for speaker in result.speakers] == ["speaker-1", "speaker-2"]
    assert [segment.speaker_id for segment in result.segments] == ["speaker-1", "speaker-2"]
    assert [(segment.start_ms, segment.end_ms) for segment in result.segments] == [
        (0, 1000),
        (1500, 2000),
    ]


def test_speaker_change_inside_one_phrase_splits_the_segment() -> None:
    result = transcript(
        phrase(("uno", 0, 1000), ("dos", 1000, 1800), ("tres", 1800, 2200)),
        turns=[Turn(0, 1000, "a"), Turn(1000, 2200, "b")],
    )

    assert [segment.speaker_id for segment in result.segments] == ["speaker-1", "speaker-2"]
    assert [segment.text for segment in result.segments] == ["uno", "dos tres"]
    assert len(result.speakers) == 2


def test_short_stretch_of_another_voice_inside_a_phrase_is_absorbed() -> None:
    result = transcript(
        phrase(("uno", 0, 1500), ("eh", 1500, 1900), ("dos", 1900, 3000)),
        turns=[Turn(0, 1500, "a"), Turn(1500, 1900, "b"), Turn(1900, 3000, "a")],
    )

    assert len(result.speakers) == 1
    assert [segment.text for segment in result.segments] == ["uno eh dos"]
    assert [(segment.start_ms, segment.end_ms) for segment in result.segments] == [(0, 3000)]


def test_short_stretch_at_the_start_of_a_phrase_joins_the_next_voice() -> None:
    result = transcript(
        phrase(("sí", 0, 300), ("claro", 300, 1500), ("que", 1500, 2500)),
        turns=[Turn(0, 300, "a"), Turn(300, 2500, "b")],
    )

    assert [segment.text for segment in result.segments] == ["sí claro que"]
    assert result.segments[0].speaker_id == "speaker-1"
    assert len(result.speakers) == 1


def test_short_stretch_at_the_end_of_a_phrase_joins_the_previous_voice() -> None:
    result = transcript(
        phrase(("vale", 0, 1200), ("ok", 1200, 1600)),
        turns=[Turn(0, 1200, "a"), Turn(1200, 1600, "b")],
    )

    assert [segment.text for segment in result.segments] == ["vale ok"]
    assert len(result.speakers) == 1


def test_short_stretches_do_not_add_up_to_a_voice_that_splits_the_phrase() -> None:
    result = transcript(
        phrase(("uno", 0, 1500), ("dos", 1500, 2100), ("tres", 2100, 2600)),
        turns=[Turn(0, 1500, "a"), Turn(1500, 2100, "b"), Turn(2100, 2600, "a")],
    )

    assert [segment.text for segment in result.segments] == ["uno dos tres"]
    assert len(result.speakers) == 1


def test_alternating_short_stretches_stay_with_the_long_voice() -> None:
    result = transcript(
        phrase(("uno", 0, 2000), ("dos", 2000, 2600), ("tres", 2600, 3000), ("cuatro", 3000, 3500)),
        turns=[
            Turn(0, 2000, "a"),
            Turn(2000, 2600, "b"),
            Turn(2600, 3000, "a"),
            Turn(3000, 3500, "b"),
        ],
    )

    assert [segment.text for segment in result.segments] == ["uno dos tres cuatro"]
    assert len(result.speakers) == 1


def test_absorbed_phrases_that_overlap_stay_ordered_without_losing_text() -> None:
    result = transcript(
        phrase(("uno", 0, 1500), ("eh", 1500, 1800)),
        phrase(("dos", 1700, 2900), ("tres", 2900, 4000)),
        turns=[Turn(0, 1500, "a"), Turn(1500, 1800, "b"), Turn(1800, 4000, "b")],
    )

    assert " ".join(segment.text for segment in result.segments) == "uno eh dos tres"
    assert all(segment.end_ms > segment.start_ms for segment in result.segments)
    assert all(
        current.end_ms <= following.start_ms
        for current, following in zip(result.segments, result.segments[1:], strict=False)
    )


def test_short_phrase_of_another_voice_between_phrases_is_kept() -> None:
    result = transcript(
        phrase(("uno", 0, 1500)),
        phrase(("yes", 1600, 1900)),
        phrase(("dos", 2000, 3500)),
        turns=[Turn(0, 1500, "a"), Turn(1600, 1900, "b"), Turn(2000, 3500, "a")],
    )

    assert [segment.speaker_id for segment in result.segments] == [
        "speaker-1",
        "speaker-2",
        "speaker-1",
    ]


def test_silent_participant_does_not_add_a_speaker() -> None:
    result = transcript(phrase(("hola", 0, 500)), turns=[Turn(0, 500, "voice-a")])

    assert len(result.speakers) == 1
    assert all(speaker.participant_id is None for speaker in result.speakers)


def test_names_and_roles_do_not_identify_voices() -> None:
    result = transcript(phrase(("hola", 0, 500)), turns=[Turn(0, 500, "ana")])

    assert result.speakers[0].speaker_id == "speaker-1"
    assert result.speakers[0].participant_id is None


def test_simultaneous_voices_assign_text_to_the_dominant_voice() -> None:
    result = transcript(
        phrase(("hola", 100, 900)),
        turns=[Turn(0, 1000, "dominant"), Turn(100, 500, "brief")],
    )

    assert len(result.speakers) == 1
    assert result.speakers[0].speaker_id == "speaker-1"
    assert result.segments[0].speaker_id == "speaker-1"


def test_nearest_turn_within_one_second_is_used_when_there_is_no_overlap() -> None:
    result = transcript(
        phrase(("temprano", 0, 100)),
        phrase(("hola", 1000, 1100)),
        turns=[Turn(0, 500, "a"), Turn(1500, 2000, "b")],
    )

    assert [segment.speaker_id for segment in result.segments] == ["speaker-1", "speaker-2"]
    assert result.segments[1].start_ms == 1000


def test_far_word_inherits_the_previous_voice_of_its_phrase() -> None:
    result = transcript(
        phrase(("uno", 0, 100), ("dos", 5000, 5100)),
        turns=[Turn(0, 100, "a")],
    )

    assert len(result.segments) == 1
    assert result.segments[0].speaker_id == "speaker-1"
    assert result.segments[0].text == "uno dos"


def test_words_without_turns_become_one_voice() -> None:
    result = transcript(phrase(("uno", 0, 100), ("dos", 200, 300)), turns=[])

    assert len(result.speakers) == 1
    assert len(result.segments) == 1
    assert result.segments[0].text == "uno dos"


def test_overlapping_phrases_are_reconciled_without_losing_text() -> None:
    result = transcript(
        phrase(("uno", 0, 1000)),
        phrase(("dos", 500, 1500)),
        turns=[],
    )

    assert [segment.text for segment in result.segments] == ["uno", "dos"]
    assert [segment.start_ms for segment in result.segments] == [0, 1000]
    assert [segment.end_ms for segment in result.segments] == [1000, 1500]
    assert all(segment.end_ms > segment.start_ms for segment in result.segments)
    assert all(
        current.end_ms <= following.start_ms
        for current, following in zip(result.segments, result.segments[1:], strict=False)
    )


def test_realistic_overlapping_asr_phrases_keep_all_text() -> None:
    result = transcript(
        phrase(("hola", 0, 500), ("mundo", 500, 1500)),
        phrase(("qué", 1400, 1800), ("tal", 1800, 2200)),
        turns=[Turn(0, 2200, "voice-a")],
    )

    assert len(result.speakers) == 1
    assert " ".join(segment.text for segment in result.segments) == "hola mundo qué tal"
    assert [segment.start_ms for segment in result.segments] == [0, 1500]
    assert [segment.end_ms for segment in result.segments] == [1500, 2200]
    assert all(
        current.end_ms <= following.start_ms
        for current, following in zip(result.segments, result.segments[1:], strict=False)
    )


def test_fully_overlapped_phrase_keeps_its_text() -> None:
    result = transcript(
        phrase(("uno", 0, 1000), ("dos", 1000, 2000)),
        phrase(("medio", 500, 800)),
        turns=[],
    )

    assert len(result.segments) == 1
    assert result.segments[0].start_ms == 0
    assert result.segments[0].end_ms == 2000
    assert result.segments[0].text == "uno dos medio"


def test_fully_overlapped_phrase_with_different_voice_keeps_text() -> None:
    result = transcript(
        phrase(("uno", 0, 1000), ("dos", 1000, 2000)),
        phrase(("medio", 500, 800)),
        turns=[Turn(0, 2000, "voice-a"), Turn(500, 800, "voice-b")],
    )

    assert len(result.speakers) == 1
    assert result.segments[0].speaker_id == "speaker-1"
    assert result.segments[0].start_ms == 0
    assert result.segments[0].end_ms == 2000
    assert result.segments[0].text == "uno dos medio"


def test_no_audio_has_an_empty_transcript() -> None:
    result = transcript(turns=[])

    assert result == Transcript(speakers=[], segments=[])


def test_segments_are_numbered_in_temporal_order_and_intervals_are_valid() -> None:
    result = transcript(
        phrase(("tarde", 1000, 1100)),
        phrase(("temprano", 0, 100)),
        turns=[Turn(0, 1100, "a")],
    )

    assert [segment.segment_id for segment in result.segments] == ["segment-1", "segment-2"]
    assert [segment.start_ms for segment in result.segments] == [0, 1000]
    assert all(segment.end_ms > segment.start_ms for segment in result.segments)
