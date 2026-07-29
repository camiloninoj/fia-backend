# fia-backend

Código fuente de las funciones Lambda de FiscalIA (FiaBot).

Una carpeta por función. El punto de entrada de cada una es
`lambda_function.py` (handler `lambda_function.lambda_handler`).

## Relación con la infraestructura

Este repositorio contiene **solo el código**. La infraestructura de cada
función (rol IAM, memoria, timeout, variables de entorno, disparadores) la
gestiona el repositorio de Terraform `sawt-fiabot-infrastructure`.

Terraform consume este repositorio como **submódulo git** (en `libs/fia-backend`)
y empaqueta cada carpeta con `archive_file` durante el `terraform apply`. El
despliegue lo ejecuta Terraform, no un pipeline de este repositorio.

Para llevar código nuevo a producción:

1. Commit + push en este repositorio.
2. En el repositorio de infraestructura, actualizar el submódulo al commit
   deseado (`git submodule update --remote`), commit del puntero, y
   `terraform apply`.

## Estado del código

| Función | Estado |
|---|---|
| FicalIAModelOrchestratorFunction | Completa (7 archivos) — patrón de referencia |
| FiscalIARAGFunction | Completa |
| FIAPresignedURLsFunction | Completa (autónoma) |
| FIADocuments | **Incompleta** — faltan archivos auxiliares |
| FIAMessageProcessing | **Incompleta** |
| FIAConversationProcessing | **Incompleta** |
| FIAUserAdminFunction | **Incompleta** |
| FIAConversationBatchFunction | **Incompleta** |
| FIABotTestMFFunctions | **Incompleta** (herramienta interna) |
| FIAResponsesRegister | **Incompleta** (herramienta interna) |

Las funciones marcadas como incompletas se despliegan pero fallan en runtime
con `ImportModuleError`: les faltan archivos auxiliares perdidos en junio de
2026. El inventario de reconstrucción (17 archivos, con el símbolo que cada
uno debe exportar) está documentado en el repositorio de infraestructura.

Se suben en su estado actual por decisión de proyecto: cerrar la importación
de lo existente y completar el código en una fase posterior.
