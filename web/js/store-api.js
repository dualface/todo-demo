export function createApiStore(baseUrl = "") {
  const todosUrl = `${baseUrl}/api/todos`;

  async function request(url, method, expectedStatus, data) {
    let response;
    try {
      response = await fetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      if (response.status === expectedStatus) {
        return expectedStatus === 204 ? undefined : await response.json();
      }
    } catch {
      throw unavailable();
    }

    if (response.status === 422) {
      throw Object.assign(new Error("标题不符合要求"), { code: "validation" });
    }
    if (response.status === 404) {
      throw Object.assign(new Error("该待办已不存在"), { code: "not_found" });
    }
    throw unavailable();
  }

  return {
    list: () => request(todosUrl, "GET", 200),
    create: (title) => request(todosUrl, "POST", 201, { title }),
    update: (id, patch) => request(`${todosUrl}/${id}`, "PATCH", 200, patch),
    remove: (id) => request(`${todosUrl}/${id}`, "DELETE", 204),
  };
}

function unavailable() {
  return Object.assign(new Error("无法连接数据服务，请稍后重试"), { code: "unavailable" });
}
