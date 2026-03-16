import httpx

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import (
    BasePushNotificationSender,
    InMemoryPushNotificationConfigStore,
    InMemoryTaskStore,
)
from a2a.types import AgentCapabilities, AgentCard, AgentSkill

from a2a.app.agent import QuoteAgent
from a2a.app.agent_executor import QuoteAgentExecutor


def build_asgi_app():
    capabilities = AgentCapabilities(
        streaming=True,
        push_notifications=True,
    )

    skill = AgentSkill(
        id="get_quote_of_the_day",
        name="Quote of the Day Tool",
        description="Provides a random inspirational quote of the day.",
        tags=["quote", "inspiration", "motivation"],
        examples=[
            "Give me a quote of the day",
            "Share an inspirational quote",
            "Motivate me with a quote",
        ],
    )

    agent_card = AgentCard(
        name="Quote Agent",
        description="Provides a quote of the day and inspirational quotes.",
        url="/",
        version="1.0.0",
        default_input_modes=QuoteAgent.SUPPORTED_CONTENT_TYPES,
        default_output_modes=QuoteAgent.SUPPORTED_CONTENT_TYPES,
        capabilities=capabilities,
        skills=[skill],
    )

    httpx_client = httpx.AsyncClient()

    push_store = InMemoryPushNotificationConfigStore()
    push_sender = BasePushNotificationSender(
        httpx_client=httpx_client,
        config_store=push_store,
    )

    request_handler = DefaultRequestHandler(
        agent_executor=QuoteAgentExecutor(),
        task_store=InMemoryTaskStore(),
        push_config_store=push_store,
        push_sender=push_sender,
    )

    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )

    app = server.build()

    async def _close_httpx():
        await httpx_client.aclose()

    app.add_event_handler("shutdown", _close_httpx)

    return app


app = build_asgi_app()
