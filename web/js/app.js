import {
  FILTERS,
  appendTodo,
  countRemaining,
  filterTodos,
  normalizeTitle,
  removeTodo,
  replaceTodo,
} from "./todo-logic.js";
import { createApiStore } from "./store-api.js";
import { createMemoryStore } from "./store-memory.js";
import { createView } from "./view.js";

const store = new URLSearchParams(location.search).get("store") === "memory"
  ? createMemoryStore()
  : createApiStore();
const state = { todos: [], filter: "all" };
let pendingChange = Promise.resolve();
const messages = {
  empty: "标题不能为空",
  too_long: "标题不能超过 200 个字符",
  invalid_char: "标题不能包含控制字符",
  not_found: "该待办已不存在",
  validation: "标题不符合要求",
  unavailable: "无法连接数据服务，请稍后重试",
};

const view = createView(document.querySelector(".app"), {
  onCreate(raw) {
    return withTitle(raw, (title) => change(async () => {
      state.todos = appendTodo(state.todos, await store.create(title));
    }));
  },
  onToggle(id, done) {
    return update(id, { done });
  },
  onEdit(id, raw) {
    return withTitle(raw, (title) => update(id, { title }));
  },
  onDelete(id) {
    return change(async () => {
      await store.remove(id);
      state.todos = removeTodo(state.todos, id);
    });
  },
  onFilter(filter) {
    if (!FILTERS.includes(filter)) return;
    state.filter = filter;
    view.clearMessage();
    render();
  },
});

function render() {
  view.render({
    visibleTodos: filterTodos(state.todos, state.filter),
    remaining: countRemaining(state.todos),
    filter: state.filter,
  });
}

function withTitle(raw, action) {
  const normalized = normalizeTitle(raw);
  if (!normalized.ok) {
    view.showMessage(messages[normalized.reason]);
    return false;
  }
  return action(normalized.title);
}

function change(action) {
  // Clear on submission so queued actions don't hide earlier request failures.
  view.clearMessage();
  const run = () => applyChange(action);
  pendingChange = pendingChange.then(run, run);
  return pendingChange;
}

async function applyChange(action) {
  try {
    await action();
  } catch (error) {
    render();
    view.showMessage(messages[error.code] ?? messages.unavailable);
    return false;
  }
  render();
  return true;
}

function update(id, patch) {
  return change(async () => {
    state.todos = replaceTodo(state.todos, await store.update(id, patch));
  });
}

change(async () => {
  state.todos = await store.list();
});
