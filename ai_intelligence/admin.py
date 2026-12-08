# ai_intelligence/admin.py
"""Admin for operators. Chunk embeddings are hidden (thousands of floats are useless on screen),
and conversation content is read-only - support staff can see that conversations exist, not edit them."""
from django.contrib import admin

from ai_intelligence.models import ChatConversation, ChatMessage, KnowledgeChunk, KnowledgeDocument, UserMemory


@admin.register(KnowledgeDocument)
class KnowledgeDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "doc_type", "source", "version", "owner", "chunk_count", "ingested_at")
    list_filter = ("doc_type",)
    search_fields = ("title", "source")
    readonly_fields = ("checksum", "embedding_model", "chunk_count", "ingested_at")


@admin.register(KnowledgeChunk)
class KnowledgeChunkAdmin(admin.ModelAdmin):
    list_display = ("document", "chunk_index", "embedding_model", "token_estimate")
    exclude = ("embedding",)
    readonly_fields = ("document", "owner", "chunk_index", "content", "embedding_model")


@admin.register(ChatConversation)
class ChatConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "message_count", "last_message_at")
    readonly_fields = ("user", "title", "summary", "summary_through_sequence", "message_count", "last_message_at")


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "sequence", "role", "token_estimate")
    readonly_fields = ("conversation", "role", "content", "sequence", "token_estimate", "metadata")


@admin.register(UserMemory)
class UserMemoryAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "content", "created_at")