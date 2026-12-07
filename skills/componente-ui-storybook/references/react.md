# Renderer React

- Componente nuevo ⇒ `<Nombre>.tsx` más `<Nombre>.stories.tsx` al lado, en la carpeta de
  componentes del proyecto (por ejemplo `src/ui/`).
- Las pantallas reciben datos por props, hooks o puertos; no importan clientes de
  infraestructura.
- Cada estado es un export CSF con sus `args`; los eventos se declaran en `argTypes` o con
  `fn()` para verlos en el panel de acciones.
- Comportamiento ⇒ test del componente (por ejemplo Testing Library) o `play` en la story.
