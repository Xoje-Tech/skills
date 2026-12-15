# Checklist de Ready

Un issue pasa a `Etapa = Listo` sólo con todos los puntos hechos. Uno que no aplica se marca
"no aplica" con el motivo.

- [ ] **Resultado comprobable:** criterios de aceptación que se pueden verificar con un
      test, un comando o un recorrido concreto.
- [ ] **Rebanada actual:** la issue pertenece a la rebanada en curso de su épica, o dice por
      qué entra antes. Un prerrequisito (deploy, login) entra sólo si la rebanada lo
      necesita. Ver [especificar con Gherkin](../../especificar-con-gherkin/SKILL.md).
- [ ] **Prioridad:** `Prioridad` (Alta, Media o Baja) puesta en el tablero por el owner o
      acordada en definir: primero lo que necesita la rebanada actual, después lo que más
      desbloquea.
- [ ] **Alcance y fuera de alcance** escritos.
- [ ] **Escenarios acordados** cuando el comportamiento o un término admite dos lecturas,
      citados y mostrados con `escenarios-md` de
      [especificar con Gherkin](../../especificar-con-gherkin/SKILL.md); si no, alcanza con
      los criterios de aceptación.
- [ ] **Diseño aprobado y visible en el issue** cuando el issue agrega una pantalla nueva
      compleja (un ajuste o una pantalla chica se construye directo y se revisa en el PR): el cuerpo del issue
      muestra las capturas del diseño aprobado (375, 768 y 1280 px) como imágenes y enlaza el
      PR donde el humano lo aprobó. Un enlace a un archivo o a un mockup sin las imágenes no
      cuenta: el humano tiene que poder aceptarlo sin abrir nada. Las imágenes se enlazan
      fijadas al commit (`https://github.com/<dueño>/<repo>/blob/<sha>/<ruta>.png?raw=true`),
      no a una rama que puede cambiar. Si el diseño todavía no existe, el issue de UI no
      está listo: antes va un issue de diseño, cuyo PR lleva las capturas en el cuerpo y
      se aprueba ahí.
- [ ] **Tamaño pequeño:** objetivo 100–250 líneas sin tests, 8 archivos o menos, unas 2 horas
      de una persona; techo 400 líneas en total. Si no cabe, se parte según
      [partir y definir tareas](partir-tareas.md).
- [ ] **Dónde tocar:** archivos y módulos de entrada, más el ADR o el documento que aplica.
- [ ] **Cómo verificar:** los comandos exactos que lo comprueban.
- [ ] **Tamaño estimado:** archivos y líneas esperadas, escritos en el issue.
- [ ] **Riesgo marcado:** ítems de alto riesgo nombrados (o "ninguno") y nivel de merge.
- [ ] **Lista de ataques** cuando toca seguridad (firmas o aprobaciones, permisos, rutas de
      archivos que se leen o escriben, datos guardados): escrita como casos de test en el
      issue. Se arma en la sesión de definir (se permite una investigación corta); el worker
      los convierte en tests antes de programar y el verificador busca lo que la lista no
      cubrió. Ejemplo (contrato de storyboard v4): la imagen de un panel es un enlace
      simbólico; `Images/` con otra capitalización; volver a v3 en un commit intermedio; una
      carpeta con un nombre Unicode parecido.
- [ ] **Dependencias mergeadas.**
- [ ] **Sin duda de producto abierta** (ninguna `duda-producto` sin responder en el issue).
