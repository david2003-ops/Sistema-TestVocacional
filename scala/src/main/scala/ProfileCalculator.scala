package vocacional

import java.text.Normalizer

case class Materia(
  nombre: String,
  nota: Double
)

case class ProfileResult(
  promedioGeneral: Double,
  perfiles: Map[String, Double],
  perfilDominante: String,
  materiasDetectadas: Int
)

object ProfileCalculator {

  private def normalizar(texto: String): String = {
    Normalizer
      .normalize(texto.toLowerCase(java.util.Locale.ROOT), Normalizer.Form.NFD)
      .replaceAll("\\p{M}", "")
      .replaceAll("[^a-z0-9 ]+", " ")
      .trim
      .replaceAll(" +", " ")
  }

  private def areaMateria(nombre: String): Option[String] = {
    val n = normalizar(nombre)
    def contiene(palabras: String*): Boolean = palabras.exists(n.contains)
    if (contiene("educacion fisica")) None
    else if (contiene("matematica", "aritmetica", "algebra")) Some("matematica")
    else if (contiene("informatica", "computacion", "programacion", "tecnologia de la informacion")) Some("informatica")
    else if (contiene("historia", "ciencias sociales", "sociales")) Some("historia")
    else if (contiene("ciencia", "fisica", "quimica", "biologia")) Some("ciencia")
    else if (contiene("comunicacion", "lenguaje", "lengua", "literatura")) Some("comunicacion")
    else if (contiene("ingles", "english")) Some("ingles")
    else None
  }

  private def buscarNota(materias: Seq[Materia], area: String): Option[Double] = {
    val notas = materias.filter(m => areaMateria(m.nombre).contains(area)).map(_.nota).sorted
    if (notas.isEmpty) None else Some(notas.sum / notas.size)
  }

  private def normalizarNota(nota: Double): Double = {
    nota * 5.0
  }

  private def calcularPonderado(
    elementos: Seq[(Option[Double], Double)]
  ): Double = {

    val disponibles = elementos.collect {
      case (Some(nota), peso) =>
        (normalizarNota(nota), peso)
    }

    if (disponibles.isEmpty) {
      0.0
    } else {

      val sumaPesos =
        disponibles.map(_._2).sum

      val resultado =
        disponibles
          .map {
            case (nota, peso) =>
              nota * peso
          }
          .sum / sumaPesos

      redondear(resultado)
    }
  }

  private def redondear(valor: Double): Double = {
    BigDecimal(valor)
      .setScale(2, BigDecimal.RoundingMode.HALF_UP)
      .toDouble
  }

  def calculate(
    materias: Seq[Materia]
  ): ProfileResult = {

    val matematica = buscarNota(materias, "matematica")
    val comunicacion = buscarNota(materias, "comunicacion")
    val ciencia = buscarNota(materias, "ciencia")
    val historia = buscarNota(materias, "historia")
    val ingles = buscarNota(materias, "ingles")
    val informatica = buscarNota(materias, "informatica")

    val tecnologico =
      calcularPonderado(
        Seq(
          informatica -> 0.50,
          matematica -> 0.30,
          ciencia -> 0.20
        )
      )

    val cientifico =
      calcularPonderado(
        Seq(
          ciencia -> 0.60,
          matematica -> 0.40
        )
      )

    val numerico =
      calcularPonderado(
        Seq(
          matematica -> 0.70,
          informatica -> 0.30
        )
      )

    val humanistico =
      calcularPonderado(
        Seq(
          historia -> 0.50,
          comunicacion -> 0.30,
          ingles -> 0.20
        )
      )

    val socialComunicativo =
      calcularPonderado(
        Seq(
          comunicacion -> 0.50,
          ingles -> 0.25,
          historia -> 0.25
        )
      )

    val perfiles = Map(
      "tecnologico" -> tecnologico,
      "cientifico" -> cientifico,
      "numerico" -> numerico,
      "humanistico" -> humanistico,
      "social_comunicativo" -> socialComunicativo
    )

    val promedio =
      if (materias.nonEmpty)
        redondear(materias.map(_.nota).sum / materias.size)
      else
        0.0

    val dominante =
      perfiles.maxBy(_._2)._1

    ProfileResult(
      promedioGeneral = promedio,
      perfiles = perfiles,
      perfilDominante = dominante,
      materiasDetectadas = materias.size
    )
  }
}