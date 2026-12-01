#!/bin/sh
# Synthetic English lesson for the E4 integration check (#77).
# Two synthetic voices alternate through explicit vocabulary, grammar, corrections,
# reinforced successes and resolved questions. It has no class or personal data.
set -eu

work=$(mktemp -d)
trap 'test ! -d "$work" || rm -r "$work"' EXIT

say() { # <index> <voice> <pitch> <text>
    espeak-ng -v "$2" -p "$3" -s 142 -w "$work/turn-$1.wav" "$4"
}

say 1 en-us+m3 30 "Good morning. Today we will practise the words borrow, lend, reliable, and deadline."
say 2 en-us+f3 80 "Can I lend your notes until tomorrow? I have a deadline for my project."
say 3 en-us+m3 30 "A small correction. You borrow something when you receive it. You lend something when you give it. Say, Can I borrow your notes?"
say 4 en-us+f3 80 "Can I borrow your notes until tomorrow? And could you lend me your notes?"
say 5 en-us+m3 30 "Excellent. Those two questions are correct, and reliable means that someone can be trusted."
say 6 en-us+f3 80 "My classmate is reliable because she always returns books before the deadline."
say 7 en-us+m3 30 "Very good use of reliable and deadline. Now remember: use fewer with countable nouns and less with uncountable nouns."
say 8 en-us+f3 80 "There are less books on the desk, but I have fewer homework today."
say 9 en-us+m3 30 "Let us correct both parts. There are fewer books on the desk, but I have less homework today."
say 10 en-us+f3 80 "Why do we use fewer with books?"
say 11 en-us+m3 30 "Because books are countable. Homework is uncountable, so we use less."
say 12 en-us+f3 80 "I have studied English since 2024. Is since for the starting point?"
say 13 en-us+m3 30 "Yes. In the present perfect, since introduces the starting point, and for introduces a duration."
say 14 en-us+f3 80 "I have studied English for two years, and I have fewer mistakes now."
say 15 en-us+m3 30 "Exactly. Your present perfect sentence and fewer mistakes are both correct."
say 16 en-us+f3 80 "Thank you. I will borrow the notes and return them before the deadline."

inputs=""
filter=""
for index in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do
    inputs="$inputs -i $work/turn-$index.wav"
    # A pause after each intervention keeps the two synthetic voices distinguishable.
    filter="$filter[$((index - 1)):a]aresample=16000,apad=pad_dur=0.8[t$index];"
done
filter="${filter}[t1][t2][t3][t4][t5][t6][t7][t8][t9][t10][t11][t12][t13][t14][t15][t16]concat=n=16:v=0:a=1,apad=whole_dur=110[out]"

# shellcheck disable=SC2086
ffmpeg -nostdin -loglevel error $inputs -filter_complex "$filter" -map "[out]" \
    -ac 1 -c:a libopus -b:a 32k -f ogg pipe:1
