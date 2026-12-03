"""Property-based API tests: Microservice APIs, 12.3.3–12.3.4, Listing 12.8.
Uses synthetic handlers, not live inference or external systems.
"""
from datetime import datetime, timezone
import json
from functools import lru_cache

import pytest
from hypothesis import given, settings, strategies as st
from jsonschema import Draft202012Validator, FormatChecker

from api_test_support import (BASE, DATA, DRIFT_HEADERS, HEADERS, OPERATIONS,
                              build, contract, validate_body, response_schema, SERVICES)

# Bounded synthetic JSON, excluding non-finite numbers and surrogate code points.
# Limit the alphabet for free text to avoid regex-dialect ambiguities around
# exotic whitespace; the existing contract is not changed by these tests.
text = st.text(alphabet=st.sampled_from(tuple(' abcdefABC0123\t\n\rè中🙂')), max_size=48)
nonempty = text.filter(lambda v: any(not c.isspace() for c in v))
scalar = st.one_of(st.none(), st.booleans(), st.integers(-10000, 10000),
                   st.floats(allow_nan=False, allow_infinity=False, width=32), text)
json_value = st.recursive(scalar, lambda child: st.one_of(
    st.lists(child, max_size=3), st.dictionaries(text, child, max_size=3)), max_leaves=8)
POSTS = [(s,p,o) for s,p,m,o in OPERATIONS if m == 'post']
DRIFT = [(s,p,o) for s,p,m,o in OPERATIONS if o['operationId'] in ('getDriftResults','getDriftAlerts')]

@lru_cache(maxsize=None)
def oracle(service, path):
    doc = contract(service)
    schema = doc['paths'][path]['post']['requestBody']['content']['application/json']['schema']
    return Draft202012Validator({'components': doc['components'], **schema},
                                format_checker=FormatChecker())

def valid_payload(operation):
    key = {'classifyReport':'report', 'answerQuestion':'question',
           'retrieveChunks':'text', 'generateResponse':'prompt'}[operation]
    fields = {key: nonempty}
    if operation == 'generateResponse':
        fields['task'] = st.sampled_from(['classification', 'question_answering'])
    return st.fixed_dictionaries(fields, optional={'unexpected': json_value})

def mixed_payload(operation):
    key = {'classifyReport':'report', 'answerQuestion':'question',
           'retrieveChunks':'text', 'generateResponse':'prompt'}[operation]
    fields = {key: json_value}
    if operation == 'generateResponse':
        fields['task'] = st.sampled_from(['classification', 'question_answering']) | json_value
    return st.one_of(st.fixed_dictionaries({}, optional={**fields,'unexpected':json_value}),
                     st.lists(json_value, max_size=3), scalar)

def check_post(service, path, operation, payload):
    expected = 200 if oracle(service,path).is_valid(payload) else 422
    with build(service) as client:
        response = client.post(
            path, content=json.dumps(payload, ensure_ascii=True),
            headers={**HEADERS, "Content-Type": "application/json"},
        )
    assert response.status_code == expected, response.text
    schema = response_schema(service, operation, expected)
    validate_body(service, response.json(), schema)

@pytest.mark.parametrize('service,path,operation', POSTS, ids=[f'{s}-{p}' for s,p,o in POSTS])
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_generated_valid_requests(service,path,operation,data):
    payload = data.draw(valid_payload(operation['operationId']), label='valid request')
    assert oracle(service,path).is_valid(payload)
    check_post(service,path,operation,payload)

@pytest.mark.parametrize('service,path,operation', POSTS, ids=[f'{s}-{p}' for s,p,o in POSTS])
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_generated_mixed_requests(service,path,operation,data):
    payload = data.draw(mixed_payload(operation['operationId']), label='mixed request')
    check_post(service,path,operation,payload)

# Compare temporal ordering independently of the application's validator.
instant = st.datetimes(min_value=datetime(2020,1,1), max_value=datetime(2030,12,31),
                       timezones=st.just(timezone.utc))

@pytest.mark.parametrize('service,path,operation', DRIFT, ids=[f'{s}-{p}' for s,p,o in DRIFT])
@settings(max_examples=100, deadline=None)
@given(start=st.one_of(st.none(), instant), end=st.one_of(st.none(), instant))
def test_generated_temporal_intervals(service,path,operation,start,end):
    params = {name:value.isoformat() for name,value in [('start_time',start),('end_time',end)] if value is not None}
    expected = 422 if start is not None and end is not None and start >= end else 200
    with build(service) as client:
        response = client.get(path, params=params, headers=DRIFT_HEADERS)
    assert response.status_code == expected, response.text
    schema = response_schema(service, operation, expected)
    validate_body(service,response.json(),schema)

@pytest.mark.parametrize('service,path', [('classification_service','/classifications'),
                                         ('api_gateway','/api/v1/classifications')])
@settings(max_examples=100, deadline=None)
@given(category=st.one_of(st.integers(-100,100), st.sampled_from(list(range(7))), text, st.booleans(), st.none()))
def test_generated_classification_responses(service,path,category):
    # Strict integer is the documented implementation choice; do not generate
    # integral floats here (JSON Schema accepts 2.0 as an integer).
    async def handler(*args):
        return dict(DATA['classifyReport'], category=category)
    expected = 200 if type(category) is int and 0 <= category <= 6 else 500
    with build(service, overrides={'classifyReport':handler}) as client:
        response = client.post(path,json={'report':'Synthetic test'},headers=HEADERS)
    assert response.status_code == expected, response.text
    schema = response_schema(service, contract(service)['paths'][path]['post'], expected)
    validate_body(service,response.json(),schema)

finite_number = st.one_of(st.integers(-10000,10000),
                           st.floats(allow_nan=False, allow_infinity=False, width=32))

@settings(max_examples=100, deadline=None)
@given(embedding=st.one_of(st.lists(finite_number, min_size=1, max_size=8),
                          st.lists(json_value, max_size=8), scalar))
def test_generated_embedding_responses(embedding):
    async def handler(*args):
        return {'chunks': [], 'embedding': embedding}
    expected = 200 if (isinstance(embedding,list) and embedding and
                       all(type(v) in (float,int) for v in embedding)) else 500
    with build('retrieval_service',overrides={'retrieveChunks':handler}) as client:
        response = client.post('/chunks/search',json={'text':'Synthetic test'})
    assert response.status_code == expected, response.text
    schema = response_schema('retrieval_service', contract('retrieval_service')['paths']['/chunks/search']['post'], expected)
    validate_body('retrieval_service',response.json(),schema)

@pytest.mark.parametrize('service,path,operation', DRIFT, ids=[f'{s}-{p}' for s,p,o in DRIFT])
@settings(max_examples=100, deadline=None)
@given(probability=st.one_of(st.floats(min_value=0,max_value=1,allow_nan=False,allow_infinity=False),
                            finite_number, text, st.booleans(), st.none()),
       detected=st.one_of(st.booleans(), st.integers(0,1), st.none()),
       start=instant,end=instant)
def test_generated_drift_responses(service,path,operation,probability,detected,start,end):
    alerts = operation['operationId'] == 'getDriftAlerts'
    key = 'alerts' if alerts else 'results'
    value = dict(BASE,p_value=probability,drift_detected=detected,
                 start_timestamp=start.isoformat(),end_timestamp=end.isoformat())
    async def handler(*args):
        return {key:[value]}
    valid = (type(probability) in (int,float) and 0 <= probability <= 1 and
             type(detected) is bool and (not alerts or detected is True) and start <= end)
    expected = 200 if valid else 500
    with build(service,overrides={operation['operationId']:handler}) as client:
        response = client.get(path,headers=DRIFT_HEADERS)
    assert response.status_code == expected, response.text
    schema = response_schema(service, operation, expected)
    validate_body(service,response.json(),schema)


# Additional properties of the API adapter, not live security/ML tests.
@settings(max_examples=40, deadline=None)
@given(fragment=text)
def test_malformed_json(fragment):
    # The object is never closed, regardless of generated string content.
    raw = '{"report":' + json.dumps(fragment)
    with build('classification_service') as client:
        response = client.post('/classifications', content=raw,
                               headers={**HEADERS, 'Content-Type': 'application/json'})
    assert response.status_code == 422
    validate_body('classification_service', response.json(),
                  response_schema('classification_service', contract('classification_service')['paths']['/classifications']['post'], 422))


@pytest.mark.parametrize('service,path,operation', DRIFT, ids=[f'{s}-{p}' for s,p,o in DRIFT])
@settings(max_examples=40, deadline=None)
@given(name=st.sampled_from(['start_time', 'end_time']),
       value=st.one_of(st.integers().map(str), st.datetimes().map(lambda dt: dt.isoformat()), st.just('bad')))
def test_invalid_timestamp_format(service, path, operation, name, value):
    with build(service) as client:
        response = client.get(path, params={name: value}, headers=DRIFT_HEADERS)
    assert response.status_code == 422
    validate_body(service, response.json(), response_schema(service, operation, 422))


@settings(max_examples=50, deadline=None)
@given(secret=st.integers(min_value=0).map(lambda n: f'SYNTHETIC_PRIVATE_{n}'))
def test_error_does_not_echo_input(secret):
    with build('classification_service') as client:
        response = client.post('/classifications', json={'report': {'private': secret}}, headers=HEADERS)
    assert response.status_code == 422
    assert secret not in response.text


@settings(max_examples=50, deadline=None)
@given(extra=json_value)
def test_unknown_response_fields_are_excluded(extra):
    async def handler(*args):
        return dict(DATA['classifyReport'], private=extra)
    with build('classification_service', overrides={'classifyReport':handler}) as client:
        response = client.post('/classifications', json={'report':'Synthetic test'}, headers=HEADERS)
    assert response.status_code == 200 and 'private' not in response.json()


@pytest.mark.parametrize('service', SERVICES)
@settings(max_examples=20, deadline=None)
@given(healthy=st.booleans())
def test_health_property(service, healthy):
    async def handler():
        return healthy
    with build(service, overrides={'healthCheck':handler}) as client:
        response = client.get('/health')
    expected = 200 if healthy else 500
    assert response.status_code == expected
    validate_body(service, response.json(), response_schema(service, contract(service)['paths']['/health']['get'], expected))


@pytest.mark.parametrize('service', ['classification_service', 'guidelines_service'])
@settings(max_examples=40, deadline=None)
@given(number=st.integers(min_value=0, max_value=100000))
def test_metrics_content_type(service, number):
    metrics = f'birads_test_total {number}\n'
    async def handler():
        return metrics
    with build(service, overrides={'getMetrics':handler}) as client:
        response = client.get('/metrics')
    assert response.status_code == 200
    assert response.headers['content-type'].startswith('text/plain')
    assert response.text == metrics


@settings(max_examples=40, deadline=None)
@given(token=st.one_of(st.none(), st.sampled_from(['test-radiologist','test-engineer']), st.integers().map(lambda n: f'unknown-{n}')))
def test_gateway_authorization_double(token):
    headers = {} if token is None else {'Authorization': f'Bearer {token}'}
    expected = 200 if token == 'test-engineer' else 403 if token == 'test-radiologist' else 401
    with build('api_gateway') as client:
        response = client.get('/api/v1/drift/results', headers=headers)
    assert response.status_code == expected
    if expected == 401:
        assert response.headers['WWW-Authenticate'] == 'Bearer'
    validate_body('api_gateway', response.json(), response_schema('api_gateway', contract('api_gateway')['paths']['/api/v1/drift/results']['get'], expected))
