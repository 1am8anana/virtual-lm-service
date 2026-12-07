import http from "node:http";

const SERVER = { host: process.env.MCP_HOST ?? "server", port: Number(process.env.MCP_PORT ?? 8765) };
const PORT = 3001;
const ANY_PAGE_MAY_CALL = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, POST, DELETE, OPTIONS",
  "access-control-allow-headers": "*",
  "access-control-expose-headers": "*",
};

http
  .createServer((request, response) => {
    if (request.method === "OPTIONS") {
      response.writeHead(204, ANY_PAGE_MAY_CALL);
      response.end();
      return;
    }
    const headers = { ...request.headers, host: `localhost:${SERVER.port}`, "x-teammate": "e2e-tester" };
    const call = http.request({ ...SERVER, path: request.url, method: request.method, headers }, (answer) => {
      response.writeHead(answer.statusCode ?? 502, { ...answer.headers, ...ANY_PAGE_MAY_CALL });
      answer.pipe(response);
    });
    call.on("error", (error) => {
      response.writeHead(502, ANY_PAGE_MAY_CALL);
      response.end(String(error));
    });
    request.pipe(call);
  })
  .listen(PORT, "127.0.0.1", () => console.log(`pass-through to ${SERVER.host}:${SERVER.port} on port ${PORT}`));
