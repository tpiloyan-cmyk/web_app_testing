import os
from typing import Dict, List
import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from framework.api_client import TwitchApiClient


BASE_URL = "https://api.twitch.tv"


class StreamItem(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    user_login: str
    user_name: str
    game_id: str
    title: str
    viewer_count: int = Field(ge=0)
    started_at: str
    language: str
    thumbnail_url: str
    type: str


class StreamsResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    data: List[StreamItem]
    pagination: Dict


def _client_with_auth() -> TwitchApiClient:
    client_id = os.getenv("TWITCH_CLIENT_ID")
    oauth_token = os.getenv("TWITCH_OAUTH_TOKEN")
    if not client_id or not oauth_token:
        pytest.skip("TWITCH_CLIENT_ID and TWITCH_OAUTH_TOKEN are required")
    headers = {
        "Client-ID": client_id,
        "Authorization": f"Bearer {oauth_token}",
    }
    return TwitchApiClient(BASE_URL, default_headers=headers)


def test_twitch_helix_requires_auth():
    client = TwitchApiClient(BASE_URL)
    response = client.get("/helix/streams", params={"first": 1}, raise_for_status=False)
    assert response.status_code in {400, 401}


def test_twitch_helix_streams_contract():
    client = _client_with_auth()
    response = client.get("/helix/streams", params={"first": 1})
    assert response.headers.get("content-type", "").startswith("application/json")

    try:
        StreamsResponse.model_validate(response.json())
    except ValidationError as exc:
        pytest.fail(f"Schema validation failed: {exc}")
