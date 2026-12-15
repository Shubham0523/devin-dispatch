import http from 'node:http'
import { generateText, streamText } from 'ai'
import { createOpenAI } from '@ai-sdk/openai'
const { withTracing } = await import(process.argv[2] + '/packages/ai/src/vercel/index.ts')
const srv = http.createServer((q, r) => { let b = ''; q.on('data', d => b += d); q.on('end', () => {
  const j = JSON.parse(b), served = process.env.SERVED ?? 'gpt-4o-2024-08-06', base = { id: 'x', created: 1, model: served }
  if (!j.stream) { r.setHeader('content-type', 'application/json'); return r.end(JSON.stringify({ ...base, object: 'chat.completion', choices: [{ index: 0, message: { role: 'assistant', content: 'hi' }, finish_reason: 'stop' }], usage: { prompt_tokens: 5, completion_tokens: 2, total_tokens: 7 } })) }
  r.setHeader('content-type', 'text/event-stream')
  for (const c of [{ choices: [{ index: 0, delta: { role: 'assistant', content: 'hi' }, finish_reason: null }] }, { choices: [{ index: 0, delta: {}, finish_reason: 'stop' }] }, { choices: [], usage: { prompt_tokens: 5, completion_tokens: 2, total_tokens: 7 } }]) r.write('data: ' + JSON.stringify({ ...base, object: 'chat.completion.chunk', ...c }) + '\n\n')
  r.end('data: [DONE]\n\n') }) })
await new Promise<void>(d => srv.listen(0, '127.0.0.1', d))
const ev: any[] = []; const ph: any = { capture: (e: any) => ev.push(e), captureImmediate: async (e: any) => { ev.push(e) }, options: {}, privacy_mode: false, flush: async () => {} }
const openai = createOpenAI({ apiKey: 'test', baseURL: `http://127.0.0.1:${(srv.address() as any).port}/v1` })
const show = async (n: string, f: () => Promise<any>) => { ev.length = 0; const t = await f(); await new Promise(r => setTimeout(r, 150)); console.log(n.padEnd(26), 'text:', t, '| recorded model:', ev.map(e => e.properties.$ai_model).join(','), '| tokens', ev[0]?.properties.$ai_input_tokens, ev[0]?.properties.$ai_output_tokens) }
const m = (o = {}) => withTracing(openai.chat('gpt-4o'), ph, { posthogDistinctId: 'u', ...o })
await show('generateText', async () => (await generateText({ model: m(), prompt: 'x' })).text)
await show('streamText', async () => { const r = streamText({ model: m(), prompt: 'x' }); let t = ''; for await (const c of r.textStream) t += c; return t })
await show('streamText with override', async () => { const r = streamText({ model: m({ posthogModelOverride: 'mine' }), prompt: 'x' }); let t = ''; for await (const c of r.textStream) t += c; return t })
srv.close()
