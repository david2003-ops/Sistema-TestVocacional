import { NextResponse } from 'next/server'
import path from 'node:path'
import { comandoPython, ejecutarProceso, ErrorProceso } from '@/lib/ejecutar-proceso'

export const runtime = 'nodejs'

// Conserva la cola local; Python también bloquea las rutas compartidas entre procesos.
let cola: Promise<unknown> = Promise.resolve()
function exclusivo<T>(tarea: () => Promise<T>): Promise<T> {
  const siguiente = cola.then(tarea, tarea)
  cola = siguiente.then(() => undefined, () => undefined)
  return siguiente
}

async function evaluarConPipeline(contenido: unknown) {
  const base = path.resolve(process.cwd(), '..')
  let texto: string
  try {
    texto = await ejecutarProceso(comandoPython(base), [
      path.join(base, 'python', 'main.py'),
    ], { cwd: base, stdin: JSON.stringify(contenido), timeoutMs: 230_000 })
  } catch (error) {
    const mensaje = error instanceof Error ? error.message : 'Falló la evaluación.'
    if (error instanceof ErrorProceso && error.codigo === 2) {
      throw Object.assign(new Error(mensaje), { esValidacion: true })
    }
    throw new Error(`No se pudo completar el integrador Python: ${mensaje}`)
  }
  const resultado = JSON.parse(texto)
  if (resultado?.status !== 'success' || !resultado.parsedData || !resultado.scalaMetrics || !resultado.resultadoVocacional) {
    throw new Error('El integrador Python devolvió una respuesta inválida.')
  }
  return resultado
}

export async function POST(request: Request) {
  try {
    const texto = await request.text()
    if (texto.length > 40_000) {
      return NextResponse.json({ error: 'La evaluación supera el tamaño permitido.' }, { status: 413 })
    }
    let payload: unknown
    try {
      payload = JSON.parse(texto)
    } catch {
      return NextResponse.json({ error: 'Los datos enviados no son JSON válido.' }, { status: 400 })
    }
    const resultado = await exclusivo(() => evaluarConPipeline(payload))
    return NextResponse.json(resultado)
  } catch (error) {
    console.error('Error del pipeline:', error)
    const mensaje = error instanceof Error ? error.message : 'Falló la evaluación.'
    const esValidacion = Boolean(error && typeof error === 'object' && 'esValidacion' in error)
    return NextResponse.json({ status: 'error', error: mensaje }, { status: esValidacion ? 400 : 500 })
  }
}
