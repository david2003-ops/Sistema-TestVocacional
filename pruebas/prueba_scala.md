# Pruebas Scala

```powershell
Push-Location scala
sbt testFull
Pop-Location
```

Resultado registrado: **5 aprobadas**, 0 fallidas, 0 errores. Suite: `scala/src/test/scala/ProfileCalculatorSuite.scala`.

Casos: cálculo de los cinco perfiles, independencia del orden, reconocimiento de alias, promedio de materias de un área y exclusión de Educación Física del área científica.

En sbt 2, `testFull` ejecuta todas las pruebas; `test` puede usar resultados incrementales y no ejecutar pruebas ya evaluadas.
