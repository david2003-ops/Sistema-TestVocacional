import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import vm from 'node:vm'

const require = createRequire(import.meta.url)
const ts = require('typescript')
const fuente = await readFile(new URL('../src/app/api/evaluar/route.ts', import.meta.url), 'utf8')
const codigo = ts.transpileModule(fuente, { compilerOptions: { module: ts.ModuleKind.CommonJS, esModuleInterop: true } }).outputText
class ErrorProceso extends Error {
  constructor(mensaje, codigo) { super(mensaje); this.codigo = codigo }
}

function ruta(ejecutarProceso) {
  const exports = {}
  vm.runInNewContext(codigo, { exports, process, Error, console: { error() {} }, require(nombre) {
    if (nombre === 'next/server') return { NextResponse: { json: (body, opciones) => ({ body, status: opciones?.status ?? 200 }) } }
    if (nombre === '@/lib/ejecutar-proceso') return { ejecutarProceso, comandoPython: () => 'python-venv', ErrorProceso }
    return require(nombre)
  } })
  return exports.POST
}
const request = texto => new Request('http://localhost/api/evaluar', { method: 'POST', body: texto })
const resultado = { status: 'success', pipeline: '[PY] ➔ [SCALA] ➔ [PROLOG] completados',
  parsedData: {}, analisis: {}, advertencias: [], scalaMetrics: {}, resultadoVocacional: {} }

test('la API llama únicamente a main.py y conserva el contrato', async () => {
  const llamadas = []
  const post = ruta(async (...args) => { llamadas.push(args); return JSON.stringify(resultado) })
  const respuesta = await post(request('{"materias": []}'))
  assert.equal(respuesta.status, 200)
  assert.deepEqual(JSON.parse(JSON.stringify(respuesta.body)), resultado)
  assert.equal(llamadas.length, 1)
  assert.equal(llamadas[0][0], 'python-venv')
  assert.match(llamadas[0][1][0], /python[/\\]main\.py$/)
  assert.equal(llamadas[0][2].timeoutMs, 230000)
  assert.equal(llamadas[0][2].stdin, '{"materias":[]}')
})

test('la API conserva errores de entrada 400 y 413 sin ejecutar Python', async () => {
  const post = ruta(() => assert.fail('No debe ejecutarse'))
  assert.equal((await post(request('{'))).status, 400)
  assert.equal((await post(request(' '.repeat(40001)))).status, 413)
})

for (const [codigoError, esperado] of [[2, 400], [1, 500], [null, 500]]) {
  test(`la API distingue código ${codigoError} como HTTP ${esperado}`, async () => {
    const post = ruta(async () => { throw new ErrorProceso('fallo', codigoError) })
    const respuesta = await post(request('{}'))
    assert.equal(respuesta.status, esperado)
    assert.equal(respuesta.body.status, 'error')
  })
}

test('la API rechaza JSON de salida malformado o incompleto', async () => {
  for (const texto of ['{', '{}']) {
    assert.equal((await ruta(async () => texto)(request('{}'))).status, 500)
  }
})

test('la cola serializa solicitudes y continúa después de un fallo', async () => {
  let activas = 0
  let total = 0
  const post = ruta(async () => {
    assert.equal(++activas, 1)
    const numero = ++total
    await new Promise(resolve => setTimeout(resolve, 10))
    activas--
    if (numero === 1) throw new ErrorProceso('fallo', 1)
    return JSON.stringify(resultado)
  })
  const respuestas = await Promise.all([post(request('{}')), post(request('{}'))])
  assert.deepEqual(respuestas.map(r => r.status), [500, 200])
})
