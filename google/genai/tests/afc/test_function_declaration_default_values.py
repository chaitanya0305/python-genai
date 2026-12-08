# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

"""Tests that parameter default values in function declarations are JSON."""

import datetime
import enum
import json
from typing import Optional
import uuid

import pydantic
import pytest

from ... import _common
from ... import _transformers as t
from ... import client as client_lib
from ... import types


class Unit(enum.Enum):
  CELSIUS = 'celsius'
  FAHRENHEIT = 'fahrenheit'


class Priority(enum.Enum):
  LOW = 1
  HIGH = 2


class Options(pydantic.BaseModel):
  verbose: bool = False


def get_weather(city: str, unit: Unit = Unit.CELSIUS) -> str:
  """Returns the weather in a city."""
  return f'20 degrees {unit.value} in {city}'


def create_task(title: str, priority: Priority = Priority.LOW) -> str:
  return title


def list_events(
    start: datetime.date = datetime.date(2025, 1, 31),
    at: datetime.time = datetime.time(9, 30),
) -> str:
  return ''


def find_user(user_id: uuid.UUID = uuid.UUID(int=1)) -> str:
  return ''


def search(tags: set[str] = frozenset({'a'}), limit: Optional[int] = None) -> str:
  return ''


def run(options: Options = Options(verbose=True)) -> str:
  return ''


_EXPECTED_DEFAULTS = [
    (get_weather, 'unit', 'celsius'),
    (create_task, 'priority', 1),
    (list_events, 'start', '2025-01-31'),
    (list_events, 'at', '09:30:00'),
    (find_user, 'user_id', '00000000-0000-0000-0000-000000000001'),
    (search, 'tags', ['a']),
    (search, 'limit', None),
    (run, 'options', {'verbose': True}),
]


@pytest.mark.parametrize('func, param_name, expected', _EXPECTED_DEFAULTS)
def test_json_schema_default_is_json_value(func, param_name, expected):
  declaration = types.FunctionDeclaration.from_callable_with_api_option(
      callable=func, use_json_schema=True
  )

  properties = declaration.parameters_json_schema['properties']
  assert properties[param_name]['default'] == expected
  # The declaration is sent to the API as JSON.
  json.dumps(_common.convert_to_dict(declaration))


@pytest.mark.parametrize(
    'func, param_name, expected',
    [
        (get_weather, 'unit', 'celsius'),
        (list_events, 'start', '2025-01-31'),
        (find_user, 'user_id', '00000000-0000-0000-0000-000000000001'),
    ],
)
def test_schema_default_is_json_value(func, param_name, expected):
  declaration = types.FunctionDeclaration.from_callable_with_api_option(
      callable=func, use_json_schema=False
  )

  assert declaration.parameters.properties[param_name].default == expected
  json.dumps(_common.convert_to_dict(declaration))


@pytest.mark.parametrize('vertexai', [False, True])
def test_tool_with_enum_default_serializes_to_json(vertexai):
  if vertexai:
    client = client_lib.Client(
        vertexai=True, project='test-project', location='us-central1'
    )
  else:
    client = client_lib.Client(api_key='test-api-key')

  tools = t.t_tools(client._api_client, [get_weather, list_events])

  body = json.loads(json.dumps(_common.convert_to_dict(tools)))
  declarations = body[0]['function_declarations']
  assert declarations[0]['parameters_json_schema']['properties']['unit'][
      'default'
  ] == 'celsius'
  assert declarations[1]['parameters_json_schema']['properties']['start'][
      'default'
  ] == '2025-01-31'
