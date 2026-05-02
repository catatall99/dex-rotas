# Dex Route API

API em Python com Flask para um capacete inteligente que recebe origem, destino e atualizacoes de localizacao, calcula uma rota e devolve instrucoes simples para um ESP32.

## Objetivo

O projeto simula o backend de navegacao de um capacete inteligente. Ele foi pensado para enviar comandos curtos e previsiveis, como:

- `vire à esquerda`
- `vire à direita`
- `siga em frente`
- `destino próximo`
- `recalculando rota`

Essas instrucoes podem ser consumidas por um ESP32 via Wi-Fi hoje e, futuramente, por Bluetooth ou outro canal de comunicacao.

## Tecnologias Usadas

- Python 3.10+
- Flask
- python-dotenv
- requests
- OpenRouteService, opcional, para rotas reais
- Simulador local de rotas para demonstracoes sem chave de API

## Estrutura do Projeto

```text
dex-route-api/
├── app.py
├── routes/
│   ├── __init__.py
│   └── navigation_routes.py
├── services/
│   ├── __init__.py
│   ├── map_service.py
│   └── navigation_service.py
├── models/
│   ├── __init__.py
│   ├── location.py
│   ├── route.py
│   └── state.py
├── utils/
│   ├── __init__.py
│   ├── errors.py
│   ├── geo.py
│   ├── responses.py
│   └── validators.py
├── .env.example
├── requirements.txt
└── README.md
```

## Como Instalar

Clone ou abra a pasta do projeto e crie um ambiente virtual:

```bash
python -m venv .venv
```

Ative o ambiente virtual:

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate
```

Instale as dependencias:

```bash
pip install -r requirements.txt
```

Crie seu arquivo de ambiente:

```bash
cp .env.example .env
```

No Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

## Configuracao

Por padrao, a API roda em modo de simulacao:

```env
MAPS_PROVIDER=simulation
ENABLE_ROUTE_SIMULATION=true
```

Para usar OpenRouteService, configure:

```env
MAPS_PROVIDER=openrouteservice
OPENROUTESERVICE_API_KEY=sua_chave_aqui
```

Se a API externa falhar e `ENABLE_ROUTE_SIMULATION=true`, o sistema usa automaticamente uma rota simulada.

## Como Rodar

```bash
python app.py
```

A API ficara disponivel em:

```text
http://localhost:5000
```

Verifique a saude do servico:

```bash
curl http://localhost:5000/health
```

## Endpoints

### GET `/`

Retorna um resumo da API e os endpoints disponiveis.

```bash
curl http://localhost:5000/
```

### POST `/route`

Cria uma rota ativa a partir de origem e destino.

Requisicao com destino por coordenadas:

```bash
curl -X POST http://localhost:5000/route \
  -H "Content-Type: application/json" \
  -d '{
    "origin": {
      "lat": -23.561684,
      "lng": -46.655981
    },
    "destination": {
      "lat": -23.55052,
      "lng": -46.633308,
      "label": "Centro de Sao Paulo"
    }
  }'
```

Requisicao com destino textual, usando simulacao:

```bash
curl -X POST http://localhost:5000/route \
  -H "Content-Type: application/json" \
  -d '{
    "origin": {
      "lat": -23.561684,
      "lng": -46.655981
    },
    "destination": "Centro de Sao Paulo"
  }'
```

Resposta esperada:

```json
{
  "success": true,
  "message": "Rota calculada com sucesso",
  "data": {
    "route_id": "uuid-da-rota",
    "provider": "simulation",
    "status": "active",
    "distance_m": 1043.2,
    "duration_s": 149.0,
    "total_steps": 4,
    "current_instruction": {
      "instruction": "siga em frente",
      "action": "straight",
      "distance_m": 333.6,
      "duration_s": 47.7
    }
  }
}
```

### GET `/instructions`

Retorna a instrucao atual para o ESP32.

```bash
curl http://localhost:5000/instructions
```

Resposta esperada:

```json
{
  "success": true,
  "message": "Instrucao atual recuperada com sucesso",
  "data": {
    "route_id": "uuid-da-rota",
    "instruction": "siga em frente",
    "action": "straight",
    "step_index": 0,
    "total_steps": 4,
    "distance_m": 333.6,
    "duration_s": 47.7,
    "status": "active",
    "recalculating": false
  }
}
```

### POST `/location`

Atualiza a localizacao atual. A API pode avancar a proxima instrucao, indicar chegada ao destino ou recalcular rota.

```bash
curl -X POST http://localhost:5000/location \
  -H "Content-Type: application/json" \
  -d '{
    "location": {
      "lat": -23.558684,
      "lng": -46.655981
    }
  }'
```

Resposta esperada:

```json
{
  "success": true,
  "message": "Localizacao atualizada com sucesso",
  "data": {
    "location": {
      "lat": -23.558684,
      "lng": -46.655981
    },
    "route_active": true,
    "route_id": "uuid-da-rota",
    "instruction": "vire à direita",
    "action": "turn_right",
    "step_index": 1,
    "total_steps": 4,
    "status": "active",
    "recalculating": false
  }
}
```

## Tratamento de Erros

Todas as respostas de erro seguem o mesmo formato:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "O campo 'origin' precisa conter lat e lng.",
    "details": {
      "origin": "Campos obrigatorios: lat e lng."
    }
  }
}
```

## Integracao Futura com ESP32

O ESP32 pode consumir `GET /instructions` em intervalos curtos via Wi-Fi. Para reduzir trafego, o firmware tambem pode enviar `POST /location` apenas quando houver mudanca relevante de GPS.

Formato recomendado para o firmware:

```json
{
  "instruction": "vire à direita",
  "action": "turn_right"
}
```

O campo `action` e estavel e facilita a conversao para vibracao, audio, LEDs ou display.

## Proximos Passos

- Persistir rotas e localizacoes em banco de dados
- Adicionar autenticacao por dispositivo
- Criar testes automatizados com pytest
- Implementar geocoding para destinos textuais
- Expor WebSocket ou MQTT para instrucoes em tempo real
- Criar adaptador Bluetooth para comunicacao direta com ESP32
- Adicionar Dockerfile e pipeline CI/CD
