"""Pure combination of transcribed words and diarization turns into a contract transcript."""

from __future__ import annotations

from dataclasses import dataclass

from app.contract import Segment, Speaker, Transcript
from app.inference.types import Phrase, Turn, Word

NEAREST_TURN_MS = 1000
MIN_PIECE_MS = 1000
NO_TURNS_VOICE = "only-voice"


@dataclass(frozen=True)
class _Piece:
    voice: str
    start_ms: int
    end_ms: int
    text: str


def _overlap(word: Word, turn: Turn) -> int:
    return max(0, min(word.end_ms, turn.end_ms) - max(word.start_ms, turn.start_ms))


def _distance(word: Word, turn: Turn) -> int:
    return max(0, turn.start_ms - word.end_ms, word.start_ms - turn.end_ms)


def _voice_for(word: Word, turns: list[Turn], previous: str | None) -> str:
    if not turns:
        return NO_TURNS_VOICE

    overlapping = [
        (_overlap(word, turn), index, turn.speaker_id) for index, turn in enumerate(turns)
    ]
    best_overlap = max(overlapping, default=None)
    if best_overlap is not None and best_overlap[0] > 0:
        return best_overlap[2]

    nearby = [
        (_distance(word, turn), index, turn.speaker_id)
        for index, turn in enumerate(turns)
        if _distance(word, turn) < NEAREST_TURN_MS
    ]
    if nearby:
        return min(nearby)[2]
    if previous is not None:
        return previous

    # The first word of a phrase far from every turn still belongs to a detected voice.
    return min((_distance(word, turn), index, turn.speaker_id) for index, turn in enumerate(turns))[
        2
    ]


def _pieces(phrase: Phrase, turns: list[Turn]) -> list[_Piece]:
    pieces: list[_Piece] = []
    previous: str | None = None
    for word in phrase.words:
        voice = _voice_for(word, turns, previous)
        previous = voice
        if pieces and pieces[-1].voice == voice:
            last = pieces[-1]
            pieces[-1] = _Piece(voice, last.start_ms, word.end_ms, f"{last.text} {word.text}")
        else:
            pieces.append(_Piece(voice, word.start_ms, word.end_ms, word.text))
    return _absorb_short_pieces(pieces)


def _join(first: _Piece, second: _Piece, voice: str) -> _Piece:
    return _Piece(voice, first.start_ms, second.end_ms, f"{first.text} {second.text}")


def _absorb_short_pieces(pieces: list[_Piece]) -> list[_Piece]:
    """Join to a neighbouring voice every stretch of a phrase shorter than MIN_PIECE_MS.

    A real change of voice inside one recognized phrase lasts longer than the short turns
    diarization detects in breaths, fillers and brief overlaps (#174). The shortest stretch goes
    first, into its longer neighbour (the previous one on a tie), until none is left.
    """
    pieces = list(pieces)
    while len(pieces) > 1:
        index = min(range(len(pieces)), key=lambda i: pieces[i].end_ms - pieces[i].start_ms)
        piece = pieces[index]
        if piece.end_ms - piece.start_ms >= MIN_PIECE_MS:
            break
        before = pieces[index - 1] if index > 0 else None
        after = pieces[index + 1] if index + 1 < len(pieces) else None
        if before is not None and (
            after is None or before.end_ms - before.start_ms >= after.end_ms - after.start_ms
        ):
            pieces[index - 1 : index + 1] = [_join(before, piece, before.voice)]
        elif after is not None:
            pieces[index : index + 2] = [_join(piece, after, after.voice)]
        pieces = _merge_same_voice(pieces)
    return pieces


def _merge_same_voice(pieces: list[_Piece]) -> list[_Piece]:
    merged: list[_Piece] = []
    for piece in pieces:
        if merged and merged[-1].voice == piece.voice:
            merged[-1] = _join(merged[-1], piece, piece.voice)
        else:
            merged.append(piece)
    return merged


def assign_speakers(phrases: list[Phrase], turns: list[Turn]) -> Transcript:
    """Build the contract transcript from phrases and exclusive speaker turns.

    Voices are declared in the order of their first segment and are never associated to a
    participant (RD-04). Simultaneous text is attributed to the dominant voice, not marked.
    """
    pieces = sorted(
        (piece for phrase in phrases for piece in _pieces(phrase, turns)),
        key=lambda piece: (piece.start_ms, piece.end_ms),
    )

    reconciled: list[_Piece] = []
    for piece in pieces:
        if not reconciled:
            reconciled.append(piece)
            continue
        previous = reconciled[-1]
        if piece.start_ms >= previous.end_ms:
            reconciled.append(piece)
            continue
        start_ms = previous.end_ms
        if start_ms < piece.end_ms:
            reconciled.append(_Piece(piece.voice, start_ms, piece.end_ms, piece.text))
        else:
            reconciled[-1] = _Piece(
                previous.voice,
                previous.start_ms,
                max(previous.end_ms, piece.end_ms),
                f"{previous.text} {piece.text}",
            )
    pieces = reconciled

    voices: dict[str, str] = {}
    speakers: list[Speaker] = []
    segments: list[Segment] = []
    for index, piece in enumerate(pieces, start=1):
        if piece.voice not in voices:
            speaker_id = f"speaker-{len(voices) + 1}"
            voices[piece.voice] = speaker_id
            speakers.append(Speaker(speaker_id=speaker_id, participant_id=None))
        segments.append(
            Segment(
                segment_id=f"segment-{index}",
                start_ms=piece.start_ms,
                end_ms=piece.end_ms,
                speaker_id=voices[piece.voice],
                text=piece.text,
            )
        )
    return Transcript(speakers=speakers, segments=segments)
