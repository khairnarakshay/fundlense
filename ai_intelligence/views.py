# ai_intelligence/views.py
"""
Phase 3: deterministic portfolio analysis endpoint. No LLM call yet - see
application/portfolio_analysis_service.py.

NOTE: `api_response` import path below is a guess (`core.utils`) based on the
function body you shared, not a confirmed location - adjust to wherever it
actually lives in your project; everything else in this file is independent
of that.
"""
import logging

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from ai_intelligence.application.chat_service import ChatInputError, ask_portfolio_question
from ai_intelligence.application.portfolio_analysis_service import get_portfolio_analysis
from ai_intelligence.application.portfolio_report_service import generate_portfolio_report
from ai_intelligence.domain.exceptions import (
    ConversationNotFound,
    LLMConfigurationError,
    LLMProviderError,
)
from ai_intelligence.memory.conversation_store import (
    append_turn,
    delete_conversation,
    list_messages_page,
    resolve_conversation,
)
from ai_intelligence.rag.selectors import conversations_for_user, get_conversation
from ai_intelligence.serializers import (
    ChatRequestSerializer,
    ConversationSerializer,
    MessageSerializer,
    MessagesQuerySerializer,
    PageQuerySerializer,
)
from core.pagination import paginate
from core.response import api_response   # <- confirm/adjust this import path

logger = logging.getLogger(__name__)


class ChatAPIView(APIView):
    """
    POST /ai/api/v1/chat/ body: {"question": "...", "conversation_id": 123}
    Creates a conversation when conversation_id is omitted and continues an
    owned conversation when it is supplied.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return api_response(400, "Validation failed.", data={"errors": serializer.errors})

        question = serializer.validated_data["text"]
        conversation_id = serializer.validated_data.get("conversation_id")

        try:
            conversation = resolve_conversation(request.user, conversation_id)
            result = ask_portfolio_question(
                request.user,
                question,
                conversation=conversation,
            )
            append_turn(
                request.user,
                conversation.id,
                question,
                result["answer"],
            )
        except ChatInputError as exc:
            return api_response(400, str(exc))
        except ConversationNotFound as exc:
            return api_response(404, str(exc))
        except LLMConfigurationError as exc:
            logger.error("AI chat misconfigured: %s", exc)
            return api_response(500, "The AI assistant is not configured correctly.")
        except LLMProviderError:
            # covers whatever LangChain/the underlying provider raised - network
            # error, rate limit, timeout, bad response - normalized to one type
            # by chat_service.py so this is the only provider-failure branch needed.
            logger.exception("AI provider error during chat for user_id=%s", request.user.id)
            return api_response(502, "The AI assistant is temporarily unavailable. Please try again.")
        except Exception:                                   # noqa: BLE001
            logger.exception("Unexpected error during chat for user_id=%s", request.user.id)
            return api_response(500, "Something went wrong.")

        result["conversation_id"] = conversation.id
        return api_response(200, "Data fetched successfully", data=result)


class ConversationListAPIView(APIView):
    """List conversations owned by the authenticated user."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = PageQuerySerializer(data=request.query_params)
        if not serializer.is_valid():
            return api_response(400, "Validation failed.", data={"errors": serializer.errors})

        params = serializer.validated_data
        queryset = conversations_for_user(request.user).order_by("-last_message_at", "-id")
        if params["q"]:
            queryset = queryset.filter(title__icontains=params["q"])

        request_data = {
            "page_no": params["page_no"],
            "page_size": params["page_size"],
        }
        conversations, pagination = paginate(
            queryset,
            request_data,
            serializer_class=ConversationSerializer,
            context={"request": request},
        )
        return api_response(
            200,
            "Data fetched successfully",
            data=conversations,
            pagination=pagination,
        )


class ConversationMessagesAPIView(APIView):
    """Return cursor-paginated messages for an owned conversation."""

    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):
        serializer = MessagesQuerySerializer(data=request.query_params)
        if not serializer.is_valid():
            return api_response(400, "Validation failed.", data={"errors": serializer.errors})

        try:
            conversation = get_conversation(request.user, conversation_id)
        except ConversationNotFound as exc:
            return api_response(404, str(exc))

        params = serializer.validated_data
        messages, has_more, next_before = list_messages_page(
            conversation,
            limit=params["limit"],
            before_sequence=params["before"],
        )
        results = MessageSerializer(messages, many=True).data
        return api_response(
            200,
            "Data fetched successfully",
            data={
                "messages": results,
                "has_more": has_more,
                "next_before": next_before,
            },
        )


class ConversationDeleteAPIView(APIView):
    """Delete a conversation owned by the authenticated user."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, conversation_id):
        try:
            delete_conversation(request.user, conversation_id)
        except ConversationNotFound as exc:
            return api_response(404, str(exc))

        return api_response(
            200,
            "Conversation deleted successfully.",
            data={"conversation_id": conversation_id},
        )


class PortfolioReportAPIView(APIView):
    """
    POST /api/ai/portfolio-report/ - the dashboard report: deterministic analysis
    + an LLM-written narrative of it. Separate from /chat/ (free-form questions).
    The narrative is cached per user, so repeated dashboard loads don't each
    cost an LLM call; "cached" in the response says which one you got.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            result = generate_portfolio_report(request.user)
        except LLMConfigurationError as exc:
            logger.error("AI report misconfigured: %s", exc)
            return api_response(500, "The AI assistant is not configured correctly.")
        except LLMProviderError:
            logger.exception("AI provider error during report for user_id=%s", request.user.id)
            return api_response(502, "The AI assistant is temporarily unavailable. Please try again.")
        except Exception:                                   # noqa: BLE001
            logger.exception("Unexpected error during report for user_id=%s", request.user.id)
            return api_response(500, "Something went wrong.")

        return api_response(200, "Data fetched successfully", data=result)


class PortfolioAnalysisAPIView(APIView):
    """POST /api/ai/portfolio-analysis/ - deterministic analysis, no LLM involved yet."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            result = get_portfolio_analysis(request.user)
        except Exception:                                   # noqa: BLE001
            logger.exception("portfolio analysis failed for user_id=%s", request.user.id)
            return api_response(500, "Something went wrong while analyzing the portfolio")

        # pydantic's model_dump(mode="json") gives JSON-safe types (dates/datetimes
        # as ISO strings) directly - no DRF serializer needed for this response.
        return api_response(200, "Data fetched successfully", data=result.model_dump(mode="json"))