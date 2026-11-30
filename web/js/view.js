function actionButton(className, text) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = className;
  button.textContent = text;
  return button;
}

function createRow(id, handlers) {
  const element = document.createElement("li");
  element.className = "todo";
  element.dataset.id = id;

  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.className = "todo-toggle";
  checkbox.setAttribute("aria-labelledby", `todo-title-${id}`);
  checkbox.addEventListener("change", () => handlers.onToggle(id, checkbox.checked));

  const title = document.createElement("span");
  title.className = "todo-title";
  title.id = `todo-title-${id}`;

  const editor = document.createElement("input");
  editor.className = "todo-edit";
  editor.setAttribute("aria-label", "编辑待办标题");
  editor.setAttribute("aria-describedby", "status");
  editor.hidden = true;

  const edit = actionButton("edit-button", "编辑");
  const remove = actionButton("delete-button", "删除");
  remove.addEventListener("click", () => handlers.onDelete(id));

  function startEditing() {
    element.classList.add("is-editing");
    title.hidden = true;
    editor.hidden = false;
    editor.value = title.textContent;
    editor.focus();
    editor.select();
  }

  function finishEditing(save, restoreFocus) {
    if (!element.classList.contains("is-editing")) return;
    element.classList.remove("is-editing");
    title.hidden = false;
    editor.hidden = true;
    if (restoreFocus) edit.focus();
    if (save && editor.value !== title.textContent) handlers.onEdit(id, editor.value);
  }

  edit.addEventListener("click", startEditing);
  title.addEventListener("dblclick", startEditing);
  editor.addEventListener("keydown", (event) => {
    if (event.isComposing || !["Enter", "Escape"].includes(event.key)) return;
    event.preventDefault();
    finishEditing(event.key === "Enter", true);
  });
  editor.addEventListener("blur", () => finishEditing(true, false));

  element.append(checkbox, title, editor, edit, remove);

  return {
    element,
    update(todo) {
      element.classList.toggle("is-done", todo.done);
      checkbox.checked = todo.done;
      title.textContent = todo.title;
      edit.setAttribute("aria-label", `编辑：${todo.title}`);
      remove.setAttribute("aria-label", `删除：${todo.title}`);
    },
  };
}

export function createView(rootElement, handlers) {
  const form = rootElement.querySelector("#new-todo-form");
  const input = rootElement.querySelector("#new-todo-title");
  const status = rootElement.querySelector("#status");
  const list = rootElement.querySelector("#todo-list");
  const remaining = rootElement.querySelector("#remaining");
  const empty = rootElement.querySelector(".empty");
  const filters = rootElement.querySelectorAll(".filters [data-filter]");
  const rows = new Map();

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const raw = input.value;
    if (await handlers.onCreate(raw) && input.value === raw) {
      input.value = "";
      input.focus();
    }
  });

  for (const button of filters) {
    button.addEventListener("click", () => handlers.onFilter(button.dataset.filter));
  }

  return {
    render({ visibleTodos, remaining: count, filter }) {
      const visibleIds = new Set(visibleTodos.map((todo) => todo.id));
      for (const [id, row] of rows) {
        if (visibleIds.has(id)) continue;
        row.element.remove();
        rows.delete(id);
      }

      // Keep existing controls in place so re-rendering does not steal focus.
      for (const [index, todo] of visibleTodos.entries()) {
        const row = rows.get(todo.id) ?? createRow(todo.id, handlers);
        rows.set(todo.id, row);
        row.update(todo);
        const current = list.children[index] ?? null;
        if (row.element !== current) list.insertBefore(row.element, current);
      }

      for (const button of filters) {
        button.setAttribute("aria-pressed", String(button.dataset.filter === filter));
      }
      remaining.textContent = count;
      empty.hidden = visibleTodos.length !== 0;
    },

    showMessage(text) {
      status.hidden = false;
      status.textContent = text;
    },

    clearMessage() {
      status.textContent = "";
      status.hidden = true;
    },
  };
}
