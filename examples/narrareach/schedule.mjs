// Node.js. Connect directly to the local demo server, without following redirects.
import { readFile } from 'node:fs/promises';
import { request } from 'node:http';

const body = await readFile(new URL('./note.json', import.meta.url));
const req = request({
  hostname: '127.0.0.1',
  port: Number(process.argv[2]),
  path: '/api/v1/notes',
  method: 'POST',
  agent: false,
  signal: AbortSignal.timeout(5000),
  headers: {
    'Authorization': 'Bearer demo-only',
    'Content-Type': 'application/json',
    'Content-Length': body.length,
    'Idempotency-Key': 'newsletter-question-001',
  },
});
const response = new Promise((resolve, reject) => {
  req.once('response', resolve);
  req.once('error', reject);
});
req.end(body);

const res = await response;
if (![202, 200].includes(res.statusCode)) {
  res.resume();
  throw new Error(`Schedule request failed (HTTP ${res.statusCode})`);
}
let data = '';
for await (const chunk of res.setEncoding('utf8')) data += chunk;
const result = JSON.parse(data);
if (result.success !== true || result.mode !== 'schedule') {
  throw new Error('Check the scheduling result before retrying.');
}
console.log(JSON.stringify(result, null, 2));
