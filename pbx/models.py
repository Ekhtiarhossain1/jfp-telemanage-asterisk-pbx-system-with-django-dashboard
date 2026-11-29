from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver


class Department(models.Model):
    name = models.CharField(max_length=50)
    extension_prefix = models.CharField(max_length=10, blank=True)
    queue_extension = models.CharField(max_length=4, unique=True, null=True, blank=True)
    ivr_option = models.CharField(max_length=1, unique=True, null=True, blank=True)

    def __str__(self):
        return self.name


class Extension(models.Model):
    extension_number = models.CharField(max_length=10, unique=True)
    display_name = models.CharField(max_length=50)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    sip_password = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.extension_number} - {self.display_name}"


class ClientProfile(models.Model):

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    shop_name = models.CharField(max_length=100, blank=True)
    extension = models.OneToOneField(
        Extension,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_profile",
    )

    def __str__(self):
        return self.shop_name or self.user.get_username()


class CallDetailRecord(models.Model):

    calldate = models.DateTimeField(null=True, blank=True)
    clid = models.CharField(max_length=80, blank=True)
    src = models.CharField(max_length=80, blank=True)
    dst = models.CharField(max_length=80, blank=True)
    dcontext = models.CharField(max_length=80, blank=True)
    channel = models.CharField(max_length=80, blank=True)
    dstchannel = models.CharField(max_length=80, blank=True)
    lastapp = models.CharField(max_length=80, blank=True)
    lastdata = models.CharField(max_length=80, blank=True)
    duration = models.IntegerField(default=0)
    billsec = models.IntegerField(default=0)
    disposition = models.CharField(max_length=45, blank=True)
    amaflags = models.IntegerField(default=0)
    accountcode = models.CharField(max_length=20, blank=True)
    uniqueid = models.CharField(max_length=150, primary_key=True)
    userfield = models.CharField(max_length=255, blank=True)

    class Meta:
        managed = False
        db_table = "cdr"
        ordering = ("-calldate",)



@receiver(post_save, sender=Extension)
@receiver(post_delete, sender=Extension)
def sync_pjsip_on_change(sender, instance, **kwargs):
    call_command('generate_pjsip')
    call_command('generate_queues')
    if instance.department and instance.department.name.casefold() == "shops":
        user, _ = get_user_model().objects.get_or_create(
            username=instance.extension_number,
            defaults={"is_active": True},
        )
        if not user.is_staff:
            ClientProfile.objects.get_or_create(
                user=user,
                defaults={
                    "shop_name": instance.display_name,
                    "extension": instance,
                },
            )


@receiver(post_save, sender=Department)
@receiver(post_delete, sender=Department)
def sync_queues_on_department_change(sender, **kwargs):
    call_command('generate_queues')
    call_command('generate_department_routes')
    call_command('generate_ivr_menu')
