# Exercise statement

Original statement (Spanish), kept verbatim for reference. Job posting: Software Engineer, Investments team, Fintual (https://jobs.lever.co/fintual/c60dc3d6-588c-4043-8451-45e2a2d66253).

## Pregunta 1: Desarrollo y Deploy de Servicio de Optimización de Portafolios

Crea un servicio en Python para estimar portafolios óptimos a partir de retornos diarios y publícalo como API REST.

Requisitos del servicio:

- Método HTTP: POST
- Endpoint: `/optimize-portfolio`
- Formato de entrada: `multipart/form-data`

Parámetros de entrada:

- `file`: archivo CSV con los retornos diarios del universo de activos en formato ticker/fecha (el header es el ticker). Archivo provisto: [`data/returns.csv`](../data/returns.csv).
- `risk_level` (float): nivel máximo de riesgo permitido.
- `max_weight` (float): peso máximo permitido por activo.

Respuesta esperada (JSON):

```json
{ "optimal_portfolio": { "ticker_1": weight_1, "ticker_2": weight_2, ... } }
```

Ejemplo de solicitud:

```bash
curl -X POST http://<YOUR_SERVICE_URL>/optimize-portfolio \
  -H "Content-Type: multipart/form-data" \
  -F "file=@returns.csv" \
  -F "risk_level=1.0" \
  -F "max_weight=0.15"
```

Puedes definir libremente la métrica de riesgo (vol, VaR, CVaR, beta, etc.), el criterio de optimalidad y el modelo de optimización (Markowitz, Black-Litterman, Uryasev, etc.).

Entrega: repositorio con el código fuente, con un README.md que explique qué método de optimización se usó y por qué, y la URL del servicio desplegado, accesible públicamente.

## Pregunta 2: Arquitectura del Servicio para Producción

Proponer una arquitectura técnica para disponibilizar el servicio como una solución escalable y accesible para clientes: componentes principales (API, orquestación, despliegue, frontend si aplica), herramientas y tecnologías sugeridas (Docker, Kubernetes, servicios cloud, CI/CD, monitoreo, etc.) y una justificación breve de las decisiones técnicas.

→ Answer: [architecture.md](architecture.md)
