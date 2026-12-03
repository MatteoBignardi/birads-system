import importlib
from pathlib import Path
from copy import deepcopy

import yaml
from fastapi import HTTPException
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SERVICES = ['api_gateway', 'classification_service', 'drift_monitoring_service', 'guidelines_service', 'llm_service', 'retrieval_service']
HEADERS = {'Authorization': 'Bearer test-radiologist'}
DRIFT_HEADERS = {'Authorization': 'Bearer test-engineer'}
BASE = dict(start_timestamp='2026-11-01T09:00:00Z', end_timestamp='2026-11-01T12:00:00Z',
            distance=-0.001, distance_threshold=0.009, p_value=0.30,
            p_value_threshold=0.05, drift_detected=False)
ALERT = dict(BASE, distance=0.021, p_value=0.01, drift_detected=True)
DATA = {'classifyReport': {'category': 2, 'reasoning': 'Valore sintetico per il test.', 'warnings': []},
        'answerQuestion': {'answer': 'Valore sintetico per il test.', 'warnings': []},
        'retrieveChunks': {'chunks':[{'text':'Test', 'document':'Test', 'section':'Test'}], 'embedding':[0.1,-0.2]},
        'generateResponse': {'response':'Valore sintetico per il test.'},
        'getDriftResults': {'results':[BASE, ALERT]}, 'getDriftAlerts': {'alerts':[ALERT]},
        'healthCheck': True, 'getMetrics':'birads_test_total 0\n'}
REQUESTS = {'classifyReport':{'report':'Test sintetico'}, 'answerQuestion':{'question':'Test sintetico'},
            'retrieveChunks':{'text':'Test sintetico'}, 'generateResponse':{'task':'classification','prompt':'Test sintetico'}}

async def synthetic_authorizer(token, role):
    if token not in {'test-radiologist','test-engineer'}: raise HTTPException(401)
    if (role,token) not in {('Radiologo','test-radiologist'),('ML Engineer','test-engineer')}:
        raise HTTPException(403)
# The authorizer is a double, not a JWT implementation.

def build(service, *, overrides=None, auth=True):
    module = importlib.import_module(f'{service}.web.app')
    handlers = {}
    for op, value in DATA.items():
        async def handler(*args, value=value): return deepcopy(value)
        handlers[op] = handler
    handlers.update(overrides or {})
    return TestClient(module.create_app(handlers, synthetic_authorizer if auth else None), raise_server_exceptions=False)

def contract(service):
    return yaml.safe_load((ROOT / 'api' / (service.replace('_', '-') + '.oas.yaml')).read_text(encoding='utf-8'))

def validate_body(service, response, schema):
    doc = contract(service)
    Draft202012Validator({'components':doc['components'], **schema}, format_checker=FormatChecker()).validate(response)

OPERATIONS = [(s,p,m,op) for s in SERVICES for p,methods in contract(s)['paths'].items() for m,op in methods.items()]


def resolve_reference(document, node):
    """Resolve local OpenAPI references for response objects."""
    while '$ref' in node:
        ref = node['$ref']
        if not ref.startswith('#/'):
            raise ValueError(f'Unsupported reference: {ref}')
        node = document
        for key in ref[2:].split('/'):
            node = node[key.replace('~1', '/').replace('~0', '~')]
    return node


def response_schema(service, operation, status):
    response = resolve_reference(contract(service), operation['responses'][str(status)])
    return response['content']['application/json']['schema']
