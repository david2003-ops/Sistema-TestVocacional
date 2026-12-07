import assert from 'node:assert/strict'
import { test } from 'node:test'
import { mkdtemp, mkdir, writeFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { comandoPython, ejecutarProceso, ErrorProceso } from '../src/lib/ejecutar-proceso.ts'

test('transmite JSON con tildes sin interpretarlo como comandos', async () => {
  const datos = JSON.stringify({ nombre: 'Matemática & echo NO', nota: 18 })
  const salida = await ejecutarProceso(process.execPath, ['-e', 'process.stdin.pipe(process.stdout)'], { stdin: datos })
  assert.equal(salida, datos)
})

test('un ejecutable ausente muestra cómo corregir la instalación', async () => {
  await assert.rejects(ejecutarProceso('motor-vocacional-inexistente', []), error =>
    error instanceof ErrorProceso && error.codigo === null && error.message.includes('PATH'))
})

test('conserva el código y el mensaje de validación de Python', async () => {
  await assert.rejects(ejecutarProceso(process.execPath, ['-e', 'console.error("Nota inválida"); process.exit(1)']), error =>
    error instanceof ErrorProceso && error.codigo === 1 && error.message.includes('Nota inválida'))
})

test('detiene procesos que superan el plazo', async () => {
  await assert.rejects(ejecutarProceso(process.execPath, ['-e', 'setInterval(() => {}, 1000)'], { timeoutMs: 150 }), /excedió el tiempo/)
})

test('prefiere .venv y respeta PYTHON_BIN', async () => {
  const base = await mkdtemp(path.join(tmpdir(), 'vocacional-python-'))
  const previo = process.env.PYTHON_BIN
  try {
    delete process.env.PYTHON_BIN
    const local = path.join(base, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
    await mkdir(path.dirname(local), { recursive: true })
    await writeFile(local, '')
    assert.equal(comandoPython(base), local)
    process.env.PYTHON_BIN = 'python-personalizado'
    assert.equal(comandoPython(base), 'python-personalizado')
  } finally {
    if (previo === undefined) delete process.env.PYTHON_BIN
    else process.env.PYTHON_BIN = previo
    await rm(base, { recursive: true, force: true })
  }
})
