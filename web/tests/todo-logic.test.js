import { test } from "node:test";
import assert from "node:assert/strict";
import {
  appendTodo,
  countRemaining,
  filterTodos,
  normalizeTitle,
  removeTodo,
  replaceTodo,
} from "../js/todo-logic.js";

const active = Object.freeze({ id: 1, title: "读书", done: false });
const completed = Object.freeze({ id: 2, title: "买菜", done: true });
const todos = Object.freeze([active, completed]);

test("normalizeTitle trims titles and validates length in Unicode code points", () => {
  const longestTitle = "😀".repeat(200);
  assert.deepEqual(normalizeTitle("  读书  "), { ok: true, title: "读书" });
  assert.deepEqual(normalizeTitle(" \t "), { ok: false, reason: "empty" });
  assert.deepEqual(normalizeTitle(longestTitle), { ok: true, title: longestTitle });
  assert.deepEqual(normalizeTitle(longestTitle + "😀"), { ok: false, reason: "too_long" });
  assert.deepEqual(normalizeTitle("读\u0000书"), { ok: false, reason: "invalid_char" });
});

test("filterTodos returns a new list for each filter", () => {
  const all = filterTodos(todos, "all");
  assert.deepEqual(all, todos);
  assert.notEqual(all, todos);
  assert.deepEqual(filterTodos(todos, "active"), [active]);
  assert.deepEqual(filterTodos(todos, "completed"), [completed]);
});

test("countRemaining counts only unfinished items", () => {
  assert.equal(countRemaining(todos), 1);
  assert.equal(countRemaining([]), 0);
});

test("append, replace and remove leave the input unchanged", () => {
  const added = { id: 3, title: "写信", done: false };
  const replacement = { ...active, title: "看书", done: true };
  assert.deepEqual(appendTodo(todos, added), [active, completed, added]);
  assert.deepEqual(replaceTodo(todos, replacement), [replacement, completed]);
  assert.deepEqual(removeTodo(todos, 1), [completed]);
});
