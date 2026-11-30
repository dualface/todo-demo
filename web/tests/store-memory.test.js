import { test } from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "../js/store-memory.js";

test("the store keeps sorted, isolated copies and does not reuse IDs", async () => {
  const store = createMemoryStore();
  const created = await store.create("读书");
  created.title = "外部改动";
  const other = await store.create("写信");
  const updated = await store.update(created.id, { done: true });
  assert.deepEqual(updated, { id: 1, title: "读书", done: true });
  updated.done = false;
  const snapshot = await store.list();
  assert.deepEqual(snapshot, [{ id: 1, title: "读书", done: true }, other]);
  snapshot[0].title = "外部改动";
  assert.equal((await store.list())[0].title, "读书");
  await store.remove(created.id);
  const next = await store.create("买菜");
  assert.deepEqual(await store.list(), [other, { id: 3, title: "买菜", done: false }]);
  assert.equal(next.id, 3);
});

test("the store rejects invalid titles and missing IDs with codes", async () => {
  const store = createMemoryStore();
  const todo = await store.create("读书");
  const validation = { name: "Error", code: "validation" };
  const notFound = { name: "Error", code: "not_found" };
  await assert.rejects(store.create(42), validation);
  await assert.rejects(store.update(todo.id, { title: null, done: true }), validation);
  await assert.rejects(store.update(999, { done: true }), notFound);
  await assert.rejects(store.remove(999), notFound);
  assert.deepEqual(await store.list(), [todo]);
});
