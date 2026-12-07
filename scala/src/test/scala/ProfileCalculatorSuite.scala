package vocacional

class ProfileCalculatorSuite extends munit.FunSuite {

  test("calcula correctamente los cinco perfiles academicos") {

    val materias = Seq(
      Materia("Matemática", 19),
      Materia("Comunicación", 11),
      Materia("Ciencia y Tecnología", 18),
      Materia("Historia y Ciencias Sociales", 13),
      Materia("Inglés", 15),
      Materia("Informática", 19)
    )

    val resultado = ProfileCalculator.calculate(materias)

    assert(math.abs(resultado.perfiles("tecnologico") - 94.0) < 0.01)
    assert(math.abs(resultado.perfiles("cientifico") - 92.0) < 0.01)
    assert(math.abs(resultado.perfiles("numerico") - 95.0) < 0.01)
    assert(math.abs(resultado.perfiles("humanistico") - 64.0) < 0.01)
    assert(math.abs(resultado.perfiles("social_comunicativo") - 62.5) < 0.01)

    assertEquals(resultado.perfilDominante, "numerico")
  }

  test("el orden de las materias no cambia los perfiles") {
    val materias = Seq(
      Materia("Historia y Ciencias Sociales", 10),
      Materia("Ciencia y Tecnología", 18),
      Materia("Matemática", 16),
      Materia("Comunicación", 14)
    )
    val resultado = ProfileCalculator.calculate(materias)
    assertEquals(resultado.perfiles, ProfileCalculator.calculate(materias.reverse).perfiles)
    assertEquals(resultado.perfiles("cientifico"), 86.0)
  }

  test("reconoce los mismos alias que Python") {
    val resultado = ProfileCalculator.calculate(Seq(
      Materia("Álgebra", 18), Materia("Literatura", 12), Materia("English", 16)
    ))
    assertEquals(resultado.perfiles("numerico"), 90.0)
    assertEquals(resultado.perfiles("social_comunicativo"), 66.67)
  }

  test("promedia todas las materias de un area") {
    val materias = Seq(Materia("Física", 10), Materia("Química", 18), Materia("Matemática", 16))
    val resultado = ProfileCalculator.calculate(materias)
    assertEquals(resultado.perfiles("cientifico"), 74.0)
    assertEquals(resultado, ProfileCalculator.calculate(materias.reverse))
  }

  test("educacion fisica no cuenta como ciencia") {
    val resultado = ProfileCalculator.calculate(Seq(
      Materia("Educación Física", 20), Materia("Historia", 12), Materia("Comunicación", 14)
    ))
    assertEquals(resultado.perfiles("cientifico"), 0.0)
  }
}
