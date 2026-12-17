# Otto

[English](README.md) · [Proyecto](https://agent-frontier.github.io/otto/) · [Guías](docs/usage.md)

Empezar de nuevo no debería obligarte a repetir los mismos errores. Tú defines el objetivo.
Otto le da al modelo una terminal Bash y una conversación que puede editar para conservar lo que le sirve.

## Por qué Otto

Imagina que un pedido aparece en dos archivos de ventas. Si el primer intento lo suma dos veces,
una comprobación del total puede detectarlo. Queremos que otro agente pueda probar una solución diferente
sin sobrescribir el trabajo anterior. Tú decides qué conservar.

| Estado | Funciones |
|---|---|
| Disponible | Terminal, navegador, historial editable, consumo y puntos de restauración. |
| Experimental | [GitHub Copilot](docs/copilot.md) con el SDK opcional para Python 3.11 o posterior. |
| En desarrollo | Rust, Tauri, intentos en espacios aislados y aprendizaje compartido. |

## Primeros pasos

Usa Linux, macOS o WSL2 en Windows, con Git y [uv](https://docs.astral.sh/uv/).

**Otto no aísla los comandos.** Bash usa tus permisos sin pedir confirmación.
Para proyectos que no sean de confianza, usa un entorno desechable.

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
uv sync --locked --python 3.12 --extra dev
uv run --no-sync otto --version
```

Verás `otto` y la versión sin consultar ningún modelo. El paquete `otto` de PyPI no es este proyecto.

Elige una [conexión](docs/usage.md#providers) o sigue la [guía de Copilot](docs/copilot.md).
Usa `uv run otto` en la terminal o `uv run otto web` en el navegador.
Los datos se guardan en `~/.otto`. No se importan cuentas ni sesiones anteriores.

## Más información

[Configuración](docs/config.md) · [Seguridad](docs/security.md) · [Entorno de trabajo](docs/workbench.md) ·
[Aplicación de escritorio](desktop/README.md) (Node 22.12+)

Otto deriva de [Microsoft FreeHand](https://github.com/microsoft/FreeHand) y se mantiene de forma independiente.
[Licencia MIT](LICENSE) · [Avisos de terceros](THIRD_PARTY_NOTICES.md)
