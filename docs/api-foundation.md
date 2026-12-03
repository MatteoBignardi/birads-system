# Base REST API riorganizzata

Importazione dello ZIP BI-RADS-Hypothesis-definitivo, in conformità al Listing 23 della relazione e al §7.2 di Peralta.

- `api/`: sei contratti OpenAPI originali, invariati.
- `services/<servizio>/src/<package>/web/`: app FastAPI ed endpoint/schemi originali; cambiati solo import e percorso dei contratti.
- `libs/birads_common/`: runtime e validazione condivisi, invariati, più un helper per il percorso dei contratti.
- `tests/api/`: suite trasversale originale, supporto adattato e conftest per gli import.
- `requirements.in` e `requirements.txt`: conservati i pin diretti originali; non sono ancora lock completi generati con pip-compile.
- `domain/` e `adapters/`: package vuoti predisposti. Authentication Service e UI non implementati. Dockerfile, Compose, pipeline ML e corpus da realizzare nelle fasi successive.

## Test dalla radice

Python 3.13 (come nel workflow originale):

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r tests/api/requirements-test.txt
python -m pytest -v tests/api/test_api_properties.py --hypothesis-show-statistics
```

## Avvio locale di un servizio (solo strato API)

```bash
PYTHONPATH=libs:services/classification-service/src python -m uvicorn classification_service.web.app:app --reload
```

I business handler e l'autorizzazione reali non sono ancora implementati. I test usano double sintetici; l'app senza handler restituisce errori previsti, non risultati clinici. Per un deployment futuro, copiare/montare il contratto e impostare `BIRADS_API_DIR` se la directory non è quella del monorepo.

## Git

Estrarre nella radice del clone esistente sul branch feature/api-foundation, non sostituire la directory .git. Controllare eventuali collisioni prima di sovrascrivere. Se `codice/`, `contratti-openapi/` o `birads_api/` sono già presenti nel clone, verificare che siano la vecchia copia prima di rimuoverli (non inclusi nello ZIP nuovo). Non eliminare file non pertinenti.
