/**
 * Reads a JSON list of cases (argv[3]) and reads each code through the SHLS editor's model in src/js
 * (argv[2]) as the editor does (with the control lines of a template when the case names a syntax).
 * Prints, per case, every problem with its 1-based line and column, its kind, its message and the
 * text of its range, as JSON for problems_test.py.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const scriptFolder = process.argv[2];
const cases = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const lines = await loadModule('template-lines.js');
const tags = await loadModule('template-tags.js');

/**
 * Imports a module of the editor by its file name.
 * @param {string} fileName - the file in src/js, e.g. "shls.js".
 * @returns {Promise<object>} the module's exports.
 */
function loadModule(fileName) {
    return import(pathToFileURL(join(scriptFolder, fileName)).href);
}

/**
 * Returns the problems of one case as the list shows them, with the text of each range.
 * @param {{code: string, template: ?string}} testCase - the SHLS text and the template syntax, or null.
 * @returns {Array<object>} line and column (1-based), kind, message and the text of the range.
 */
function buildCaseReport(testCase) {
    const syntax = testCase.template ? tags.getTemplateSyntax(testCase.template) : null;
    const model = lines.parseCodeModel(testCase.code, syntax);
    const codeLines = testCase.code.split('\n');
    return model.problems.map(problem => ({
        line: problem.line + 1,
        column: problem.column == null ? null : problem.column + 1,
        kind: problem.kind,
        msg: problem.msg,
        text: problem.column == null ? null : codeLines[problem.line].slice(problem.column, problem.endColumn ?? problem.column),
    }));
}

console.log(JSON.stringify(cases.map(buildCaseReport)));
