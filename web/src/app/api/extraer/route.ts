import { NextResponse } from 'next/server'
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { comandoPython, ejecutarProceso } from '@/lib/ejecutar-proceso'

export const runtime = 'nodejs'
const MAX_PDF_BYTES = 10 * 1024 * 1024
const MAX_ARCHIVOS = 20

type Materia = { nombre: string; nota: number }

function claveMateria(nombre: string): string {
  return nombre
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .replace(/[^a-z0-9 ]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function combinarMaterias(listas: Materia[][]): Materia[] {
  const agrupadas = new Map<string, { nombre: string; notas: number[] }>()
  for (const lista of listas) {
    for (const item of lista) {
      const nombre = String(item.nombre ?? '').trim()
      const nota = Number(item.nota)
      if (!nombre || !Number.isFinite(nota)) continue
      const clave = claveMateria(nombre)
      const actual = agrupadas.get(clave)
      if (actual) actual.notas.push(nota)
      else agrupadas.set(clave, { nombre, notas: [nota] })
    }
  }
  return Array.from(agrupadas.values()).map(v => ({
    nombre: v.nombre,
    nota: Math.round((v.notas.reduce((a, b) => a + b, 0) / v.notas.length) * 100) / 100,
  }))
}

export async function POST(request: Request) {
  let carpetaTemporal: string | undefined
  try {
    const formData = await request.formData()
    const archivos = formData.getAll('files').filter((v): v is File => v instanceof File)
    // Compatibilidad con la versión anterior (un solo campo "file")
    if (archivos.length === 0) {
      const unico = formData.get('file')
      if (unico instanceof File) archivos.push(unico)
    }

    if (archivos.length === 0) {
      return NextResponse.json({ error: 'Selecciona al menos un certificado PDF.' }, { status: 400 })
    }
    if (archivos.length > MAX_ARCHIVOS) {
      return NextResponse.json({ error: `Puedes subir hasta ${MAX_ARCHIVOS} certificados a la vez.` }, { status: 400 })
    }

    for (const archivo of archivos) {
      if (!archivo.name.toLowerCase().endsWith('.pdf') || archivo.size > MAX_PDF_BYTES || archivo.size === 0) {
        return NextResponse.json({ error: `"${archivo.name}": se requiere un PDF válido de hasta 10 MB.` }, { status: 400 })
      }
    }

    carpetaTemporal = await mkdtemp(path.join(tmpdir(), 'vocacional-'))
    const base = path.resolve(process.cwd(), '..')

    const resultados = [] as { nombre: string; parsed: { promedio_general: number | null; materias: Materia[]; advertencias?: string[] } }[]
    for (let i = 0; i < archivos.length; i++) {
      const archivo = archivos[i]
      const contenido = Buffer.from(await archivo.arrayBuffer())
      if (contenido.subarray(0, 5).toString('ascii') !== '%PDF-') {
        return NextResponse.json({ error: `"${archivo.name}" no es un PDF válido.` }, { status: 400 })
      }
      const pdfTemporal = path.join(carpetaTemporal, `certificado_${i}.pdf`)
      const jsonTemporal = path.join(carpetaTemporal, `notas_${i}.json`)
      await writeFile(pdfTemporal, contenido)
      await ejecutarProceso(comandoPython(base), [
        path.join(base, 'python', 'parser.py'),
        '--input', pdfTemporal,
        '--output', jsonTemporal,
      ], { cwd: base, timeoutMs: 30_000 })
      const parsed = JSON.parse(await readFile(jsonTemporal, 'utf8'))
      resultados.push({ nombre: archivo.name, parsed })
    }

    const materiasCombinadas = combinarMaterias(resultados.map(r => (r.parsed.materias ?? []) as Materia[]))
    const advertencias: string[] = []
    for (const r of resultados) {
      for (const aviso of (r.parsed.advertencias ?? [])) {
        advertencias.push(`${r.nombre}: ${aviso}`)
      }
    }
    if (resultados.length > 1) {
      advertencias.unshift(`Se combinaron ${resultados.length} certificados. Las materias repetidas entre certificados se promediaron.`)
    }

    // Recalcular análisis con las materias combinadas usando el procesador Python (fuente de verdad)
    const payload = {
      archivo_analizado: resultados.length === 1
        ? resultados[0].nombre.slice(0, 150)
        : `${resultados.length} certificados: ${resultados.map(r => r.nombre).join(', ')}`.slice(0, 150),
      materias: materiasCombinadas,
    }
    const texto = await ejecutarProceso(comandoPython(base), [
      path.join(base, 'python', 'procesar_notas.py'),
    ], { cwd: base, stdin: JSON.stringify(payload), timeoutMs: 15_000 })
    const evaluado = JSON.parse(texto)

    return NextResponse.json({
      status: 'preview_ok',
      parsedData: {
        archivo_analizado: payload.archivo_analizado,
        promedio_general: evaluado.parsedData?.promedio_general ?? null,
        materias: evaluado.parsedData?.materias ?? materiasCombinadas,
      },
      analisis: evaluado.analisis,
      advertencias: [...advertencias, ...(evaluado.advertencias ?? [])],
    })
  } catch (error) {
    const mensaje = error instanceof Error ? error.message : 'No se pudo leer el/los certificado(s).'
    console.error('Error de extracción:', error)
    return NextResponse.json({ error: mensaje }, { status: 400 })
  } finally {
    if (carpetaTemporal) await rm(carpetaTemporal, { recursive: true, force: true }).catch(() => {})
  }
}
