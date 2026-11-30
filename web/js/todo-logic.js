export const MAX_TITLE_LENGTH = 200;
export const FILTERS = ["all", "active", "completed"];

export function normalizeTitle(raw) {
  const title = raw.trim();
  if (!title) return { ok: false, reason: "empty" };
  if ([...title].length > MAX_TITLE_LENGTH) return { ok: false, reason: "too_long" };
  if (/\p{Cc}/u.test(title)) return { ok: false, reason: "invalid_char" };
  return { ok: true, title };
}

export function filterTodos(todos, filter) {
  if (filter === "active") return todos.filter((todo) => !todo.done);
  if (filter === "completed") return todos.filter((todo) => todo.done);
  return [...todos];
}

export function countRemaining(todos) {
  return todos.reduce((count, todo) => count + Number(!todo.done), 0);
}

export function appendTodo(todos, todo) {
  return [...todos, todo];
}

export function replaceTodo(todos, replacement) {
  return todos.map((todo) => (todo.id === replacement.id ? replacement : todo));
}

export function removeTodo(todos, id) {
  return todos.filter((todo) => todo.id !== id);
}
