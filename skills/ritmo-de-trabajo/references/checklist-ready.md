# Checklist de Ready

Un issue pasa a `Etapa = Listo` sólo con todos los puntos hechos. Uno que no aplica se marca
"no aplica" con el motivo.

- [ ] **Resultado comprobable:** criterios de aceptación que se pueden verificar con un
      test, un comando o un recorrido concreto.
- [ ] **Alcance y fuera de alcance** escritos.
- [ ] **Escenarios acordados** cuando cambia el comportamiento, citados y mostrados con
      `escenarios-md` de [especificar con Gherkin](../../especificar-con-gherkin/SKILL.md).
- [ ] **Diseño aprobado** cuando cambia la UI.
- [ ] **Tamaño pequeño:** unas 400 líneas; si no cabe, se parte en issues.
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
