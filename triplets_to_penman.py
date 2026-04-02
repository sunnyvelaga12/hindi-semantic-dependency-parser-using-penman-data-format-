#!/usr/bin/env python3
"""
triplets_to_penman.py
---------------------
Converts the triplets JSON file (output of triplets.py) into a
properly indented AMR-style Penman text file.

Usage:
    python3 triplets_to_penman.py <input_triplets.json> <output_penman.txt>

Example:
    python3 triplets_to_penman.py output_triplets.json penman_final.txt

Input  (triplets.json):
    [
      {
        "id":          "Geo_ncert_6stnd_2ch_0001a",
        "input_text":  "पिछले अध्याय में आप यह पढ चुके हैं।",
        "target_text": "(x5 / paDa_1 :k7p (x2 / aXyAya_1 :mod (x1 / piCalA_8)) ...)"
      },
      ...
    ]

Output  (penman_final.txt):
    # ::id   Geo_ncert_6stnd_2ch_0001a
    # ::snt  पिछले अध्याय में आप यह पढ चुके हैं।
    # ::tok  पिछले अध्याय में आप यह पढ चुके हैं।
    (x5 / paDa_1
        :k7p (x2 / aXyAya_1
            :mod (x1 / piCalA_8))
        :k1 (x3 / $addressee)
        :k2 (x4 / $wyax))

    # ::id   Geo_ncert_6stnd_2ch_0002a
    ...
"""

import json
import sys
import argparse


# =============================================================================
# PENMAN PRETTY-PRINTER
# =============================================================================

def pretty_penman(inline: str) -> str:
    """
    Convert an inline Penman string into properly indented Penman format.

    Input  : (x5 / concept :k7p (x2 / concept :mod (x1 / concept)) :k1 (x3 / concept))
    Output :
        (x5 / concept
            :k7p (x2 / concept
                :mod (x1 / concept))
            :k1 (x3 / concept))

    Rules:
      - Each ':relation' starts on a new line indented by current depth.
      - Child node '(xN / ...)' stays on the same line as its ':relation'.
      - Closing ')' closes immediately after the last child.
      - Indentation is 4 spaces per depth level.
    """
    result = []
    depth  = 0
    s      = inline.strip()
    n      = len(s)
    i      = 0

    while i < n:
        ch = s[i]

        if ch == '(':
            result.append('(')
            depth += 1

        elif ch == ')':
            depth -= 1
            result.append(')')

        elif ch == ':':
            # Every relation label starts on a fresh indented line
            result.append('\n' + '    ' * depth + ':')

        else:
            result.append(ch)

        i += 1

    return ''.join(result)


# =============================================================================
# MAIN CONVERSION
# =============================================================================

def convert(input_path: str, output_path: str):
    # ── read triplets JSON ────────────────────────────────────────────────────
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"ERROR: input file not found -> {input_path}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: invalid JSON in {input_path} -> {e}")
        sys.exit(1)

    if not isinstance(data, list):
        print("ERROR: expected a JSON array at the top level.")
        sys.exit(1)

    print(f"Input        : {input_path}")
    print(f"Output       : {output_path}")
    print(f"Sentences    : {len(data)}")

    # ── convert each item ─────────────────────────────────────────────────────
    blocks  = []
    skipped = []

    for item in data:
        sent_id     = item.get('id',          '').strip()
        input_text  = item.get('input_text',  '').strip()
        target_text = item.get('target_text', '').strip()

        if not sent_id:
            skipped.append(('?', 'Missing id field'))
            continue
        if not target_text:
            skipped.append((sent_id, 'Empty target_text'))
            continue

        # pretty-print the inline Penman string
        penman_graph = pretty_penman(target_text)

        block = (
            f"# ::id {sent_id}\n"
            f"# ::snt {input_text}\n"
            f"# ::tok {input_text}\n"
            f"{penman_graph}"
        )
        blocks.append(block)

    # ── write output ──────────────────────────────────────────────────────────
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(blocks))
        if blocks:
            f.write('\n')

    # ── summary ───────────────────────────────────────────────────────────────
    print(f"\nDone.")
    print(f"  Converted : {len(blocks)}")
    print(f"  Skipped   : {len(skipped)}")

    if skipped:
        print("\nSkipped:")
        for sid, reason in skipped:
            print(f"  [{sid}]  ->  {reason}")

    print(f"\nOutput written to: {output_path}")


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Convert triplets JSON to indented AMR-style Penman text.'
    )
    parser.add_argument('input',  help='Input triplets JSON  e.g. output_triplets.json')
    parser.add_argument('output', help='Output Penman .txt   e.g. penman_final.txt')
    args = parser.parse_args()
    convert(args.input, args.output)