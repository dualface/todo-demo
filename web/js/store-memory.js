function storeError(code, message) {
  return Object.assign(new Error(message), { code });
}

function checkTitle(title) {
  if (typeof title !== "string") {
    throw storeError("validation", "标题必须是字符串");
  }
}

export function createMemoryStore() {
  const todos = new Map();
  let nextId = 1;

  function find(id) {
    const todo = todos.get(id);
    if (!todo) throw storeError("not_found", "该待办已不存在");
    return todo;
  }

  return {
    async list() {
      return Array.from(todos.values(), (todo) => ({ ...todo }));
    },

    async create(title) {
      checkTitle(title);
      const todo = { id: nextId++, title, done: false };
      todos.set(todo.id, todo);
      return { ...todo };
    },

    async update(id, patch) {
      const todo = find(id);
      if (patch === null || typeof patch !== "object" || Array.isArray(patch)) {
        throw storeError("validation", "更新内容必须是对象");
      }
      const updated = { ...todo };
      if (Object.hasOwn(patch, "title")) {
        const { title } = patch;
        checkTitle(title);
        updated.title = title;
      }
      if (Object.hasOwn(patch, "done")) {
        const { done } = patch;
        if (typeof done !== "boolean") {
          throw storeError("validation", "完成状态必须是布尔值");
        }
        updated.done = done;
      }
      todos.set(id, updated);
      return { ...updated };
    },

    async remove(id) {
      find(id);
      todos.delete(id);
    },
  };
}
