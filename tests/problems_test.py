"""The problems of SHLS code with their exact place: line, column and the text of the range.

    python3 tests/problems_test.py

Each case is a broken SHLS text (or a template) and the problems the editor lists for it: the line
and column (1-based) where the range starts, the kind, the start of the message and the text the
code view underlines. Runs in Node (tests/problems/report.mjs) on the modules in src/js."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'src', 'js')
failed = []

# (name, code, template syntax or None, [(line, column, kind, start of the message, underlined text)])
CASES = [
    ('a tab as the first character', 'Product\n Name\n\tPrice\n\nProduct\n Apple\n 1.20\n', None,
     [(3, 1, 'error', 'A tab in the indentation - SHLS counts spaces only, so this line is read as a section name', '\t')]),
    ('a tab after spaces', 'Product\n Name\n \tPrice\n\nProduct\n Apple\n 1.20\n', None,
     [(3, 2, 'error', 'A tab in the indentation - SHLS counts spaces only, so the tab is passed over', '\t')]),
    ('an indentation that is no whole level', 'Product\n  Name\n  Price\n\nProduct\n  Apple\n 1.20\n', None,
     [(6, 3, 'warn', 'This record of "Product" has 1 of 2 values', 'Apple'),
      (7, 1, 'warn', 'Indented by 1 space - not a whole level of 2 spaces; indent by a multiple of 2', ' '),
      (7, 2, 'warn', 'SHLS readers ignore this line', '1.20')]),
    ('two levels deeper', 'Product\n Name\n Price\n\nProduct\n Apple\n   1.20\n', None,
     [(6, 2, 'warn', 'This record of "Product" has 1 of 2 values', 'Apple'),
      (7, 3, 'warn', 'Indented 2 levels deeper than the line above', ' '),
      (7, 4, 'warn', 'SHLS readers ignore this line', '1.20')]),
    ('a key twice', 'Product\n Name\n Name\n\nProduct\n Apple\n Pear\n', None,
     [(3, 2, 'error', 'The key "Name" is twice in the key block', 'Name')]),
    ('a key like a value', 'Product\n Name\n 12\n\n Apple\n 1.20\n', None,
     [(3, 2, 'warn', '"12" looks like a value but stands in the key block', '12')]),
    ('two blank lines after the key block', 'Product\n Name\n Price\n\n\n Apple\n 1.20\n', None,
     [(4, 1, 'warn', '2 blank lines after the key block of "Product"', '')]),
    ('a short last record', 'Product\n Name\n Price\n Stock\n\n Apple\n 1.20\n 5\n Pear  \n 0.90\n', None,
     [(9, 2, 'warn', 'This record of "Product" has 2 of 3 values - add the values of its last keys', 'Pear')]),
    ('a record without its blank line', 'Product\n Name\n Price\n\n Apple\n 1.20\n\n Pear\n 0.90\n Fig\n 2\n\n Kiwi\n 3\n', None,
     [(10, 2, 'warn', 'No blank line before this record of "Product"', 'Fig')]),
    ('a key block after a blank line', 'Product\n\n Name\n Price\n\n Apple\n 1\n', None,
     [(3, 2, 'warn', '"Product" has no key block yet', 'Name')]),
    ('a section without key block', 'Product\nOther\n Name\n', None,
     [(1, 1, 'warn', 'The section "Product" has no key block', 'Product')]),
    ('a value without indentation', 'Product\n Name\n\nApple\n', None,
     [(4, 1, 'warn', 'The section "Apple" has no key block', 'Apple')]),
    ('an indented first line', '  Name\n  Price\n\n  1\n', None,
     [(1, 1, 'warn', 'The first line is read as a section name', '  ')]),
    ('a control line inside a record', 'order\n label\n quantity\n\n Pencil\n{{#more}}\n 2\n{{/more}}\n', 'mustache',
     [(6, 1, 'error', 'A line of section tags belongs between complete records', '{{#more}}')]),
    ('a placeholder tag left open', 'order\n label\n\n{{#items}}\n {{label}}\n', 'mustache',
     [(4, 1, 'error', 'The section {{#items}} stays open', '{{#items}}')]),
    ('Windows line breaks', 'Product\r\n Name\r\n Name\r\n\r\n Apple\r\n Pear\r\n', None,
     [(3, 2, 'error', 'The key "Name" is twice in the key block', 'Name')]),
    ('valid code', 'Product\n Name\n Price\n\nProduct\n Apple\n 1.20\n Pear\n 0.90\n', None, []),
]


def check_that(ok, text):
    """Prints one result line and notes a failure.

    Args:
        ok (bool): True when the check holds.
        text (str): what is checked.

    Returns:
        None: the result is printed and a failure is noted.
    """
    print(('ok    ' if ok else 'FAIL  ') + text, flush=True)
    if not ok:
        failed.append(text)


def run_report(cases):
    """Runs tests/problems/report.mjs in Node on the cases.

    Args:
        cases (list[dict]): each with `code` (str) and `template` (str or None).

    Returns:
        list[list[dict]]: the problems of each case, in order.
    """
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as file:
        json.dump(cases, file)
    try:
        run = subprocess.run(['node', os.path.join(HERE, 'problems', 'report.mjs'), SCRIPTS, file.name],
                             capture_output=True, text=True, timeout=120)
    finally:
        os.unlink(file.name)
    if run.returncode:
        print(run.stderr)
        sys.exit('report.mjs failed')
    return json.loads(run.stdout)


def is_expected(problem, expected):
    """Tells whether a problem of the report is the expected one.

    Args:
        problem (dict): line, column, kind, msg and text of the report.
        expected (tuple): line, column, kind, start of the message, underlined text.

    Returns:
        bool: True when all five match.
    """
    line, column, kind, message, text = expected
    return (problem['line'], problem['column'], problem['kind'], problem['text']) == (line, column, kind, text) and problem['msg'].startswith(message)


def check_cases():
    """Checks every case of CASES: the same number of problems, each at its place with its range.

    Returns:
        None: the results are printed.
    """
    reports = run_report([{'code': code, 'template': syntax} for _, code, syntax, _ in CASES])
    for (name, _, _, expected), problems in zip(CASES, reports):
        matches = len(problems) == len(expected) and all(is_expected(problem, item) for problem, item in zip(problems, expected))
        check_that(matches, f'{name}: {[(p["line"], p["column"], p["kind"], p["text"], p["msg"][:60]) for p in problems]}')


if __name__ == '__main__':
    check_cases()
    print(f'\n{len(CASES) - len(failed)} of {len(CASES)} cases ok')
    sys.exit(1 if failed else 0)
