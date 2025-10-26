from django.db.models.signals import post_save, post_delete, m2m_changed
from django.dispatch import receiver
from apps.chat.models import ChatUser, ChatMessage, ChatBan

# Sección: signals

@receiver(post_save, sender=ChatUser)
def notify_user_joined(sender, instance, created, **kwargs):
    if created:
        ChatMessage.objects.create(
            chat_room=instance.chat_room,
            user=None,  
            content=f"🔹 {instance.user.username} se ha unido al chat.",
            is_system=True
        )

@receiver(post_delete, sender=ChatUser)
def notify_user_left(sender, instance, **kwargs):
    ChatMessage.objects.create(
        chat_room=instance.chat_room,
        user=None,
        content=f"❌ {instance.user.username} ha salido del chat.",
        is_system=True
    )

@receiver(m2m_changed, sender=ChatUser.bans.through)
def notify_user_banned(sender, instance, action, reverse, model, pk_set, **kwargs):
    if action == "post_add":
        for ban_id in pk_set:
            ban = ChatBan.objects.get(id=ban_id)
            ChatMessage.objects.create(
                chat_room=instance.chat_room,
                user=None,
                content=f"🚫 {instance.user.username} ha sido baneado del chat.",
                is_system=True
            )

@receiver(m2m_changed, sender=ChatUser.bans.through)
def notify_user_unbanned(sender, instance, action, reverse, model, pk_set, **kwargs):
    if action == "post_remove":
        for ban_id in pk_set:
            ban = ChatBan.objects.get(id=ban_id)
            ChatMessage.objects.create(
                chat_room=instance.chat_room,
                user=None,
                content=f"✅ {instance.user.username} ha sido desbaneado y puede volver al chat.",
                is_system=True
            )