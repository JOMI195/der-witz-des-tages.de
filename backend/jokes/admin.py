from django.contrib import admin, messages
from django.contrib.admin.views.main import ChangeList
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from django.utils.text import Truncator

from .models import Joke, JokeOfTheDay, JokePicture, ShareableImage, SubmittedJoke
from .similarity import Match
from .submissions import approve_submissions, find_conflicts


@admin.register(Joke)
class JokeAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "text",
        "created_at",
        "created_by",
    )
    search_fields = ("text",)
    list_filter = (
        "created_at",
        "created_by",
        "joke_of_the_day_selection_weight",
    )
    list_per_page = 50
    ordering = ("-created_at",)

    def joke_picture_display(self, obj):
        if hasattr(obj, "joke_picture") and obj.joke_picture and obj.joke_picture.image:
            return format_html(
                '<img src="{}" width="200" height="200" />', obj.joke_picture.image.url
            )
        return "No picture created yet"

    def shareable_image_display(self, obj):
        if (
            hasattr(obj, "shareable_image")
            and obj.shareable_image
            and obj.shareable_image.image
        ):
            return format_html(
                '<img src="{}" width="200" height="200" />',
                obj.shareable_image.image.url,
            )
        return "No picture created yet"

    joke_picture_display.short_description = "Joke picture"
    shareable_image_display.short_description = "Shareable Image"

    readonly_fields = (
        "joke_picture_display",
        "shareable_image_display",
        "created_at",
    )
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "text",
                    "created_at",
                    "created_by",
                    "joke_of_the_day_selection_weight",
                    "joke_picture_display",
                    "shareable_image_display",
                )
            },
        ),
    )


@admin.register(JokePicture)
class JokePictureAdmin(admin.ModelAdmin):
    list_display = ("id", "joke", "created_at")
    search_fields = ("joke__text",)
    list_filter = ("created_at",)
    ordering = ("-created_at",)

    def joke_picture_display(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="200" height="200" />', obj.image.url
            )
        return "Something went wrong - no picture"

    joke_picture_display.short_description = "Joke picture"

    readonly_fields = (
        "joke_picture_display",
        "created_at",
    )
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "joke",
                    "created_at",
                    "joke_picture_display",
                )
            },
        ),
    )


@admin.register(ShareableImage)
class ShareableImageAdmin(admin.ModelAdmin):
    list_display = ("id", "joke", "created_at")
    search_fields = ("joke__text",)
    list_filter = ("created_at",)
    ordering = ("-created_at",)

    def shareable_image_display(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="200" height="200" />', obj.image.url
            )
        return "Something went wrong - no picture"

    def story_image_display(self, obj):
        if obj.story_image:
            return format_html(
                '<img src="{}" width="200" height="356" />', obj.story_image.url
            )
        return "No story image"

    shareable_image_display.short_description = "Joke picture"
    story_image_display.short_description = "Story image"

    readonly_fields = (
        "shareable_image_display",
        "story_image_display",
        "created_at",
    )
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "joke",
                    "created_at",
                    "shareable_image_display",
                    "story_image_display",
                )
            },
        ),
    )


@admin.register(JokeOfTheDay)
class JokeOfTheDayAdmin(admin.ModelAdmin):
    list_display = ("id", "joke", "created_at")
    search_fields = (
        "joke",
        "created_at",
    )
    list_filter = ("created_at",)
    list_per_page = 50
    ordering = ("-created_at",)

    readonly_fields = ("created_at",)

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "joke",
                    "created_at",
                )
            },
        ),
    )


def _short(text: str) -> str:
    return Truncator(text).chars(80)


def _match_link(match: Match):
    if match.kind == "joke":
        url = reverse("admin:jokes_joke_change", args=[match.pk])
        label = "joke"
    else:
        url = reverse("admin:jokes_submittedjoke_change", args=[match.pk])
        label = "older submission"
    return format_html(
        '{}% like {} <a href="{}">#{}</a> "{}"',
        round(match.score),
        label,
        url,
        match.pk,
        _short(match.text),
    )


class SimilarListFilter(admin.SimpleListFilter):
    title = "too similar"
    parameter_name = "similar"

    def lookups(self, request, model_admin):
        return (("yes", "Yes"), ("no", "No"))

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(pk__in=find_conflicts().keys())
        if self.value() == "no":
            return queryset.exclude(pk__in=find_conflicts().keys())
        return queryset


class SubmittedJokeChangeList(ChangeList):
    def get_results(self, request):
        super().get_results(request)
        conflicts = find_conflicts(obj.pk for obj in self.result_list)
        for obj in self.result_list:
            obj.similar_match = conflicts.get(obj.pk)


@admin.register(SubmittedJoke)
class SubmittedJokeAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "text",
        "most_similar",
        "created_at",
        "created_by",
        "is_approved",
    )
    search_fields = ("text",)
    list_filter = (SimilarListFilter, "created_at", "created_by", "is_approved")
    list_per_page = 50
    ordering = ("-created_at",)
    actions = ["approve_joke"]

    readonly_fields = ("created_at", "is_approved")

    fieldsets = (
        (
            None,
            {"fields": ("text", "created_by", "created_at", "is_approved")},
        ),
    )

    def get_changelist(self, request, **kwargs):
        return SubmittedJokeChangeList

    @admin.display(description="Most similar")
    def most_similar(self, obj):
        match = getattr(obj, "similar_match", None)
        return _match_link(match) if match else "-"

    @admin.action(description="Approve selected jokes")
    def approve_joke(self, request, queryset):
        approved, conflicts = approve_submissions(
            queryset.filter(is_approved=False).order_by("created_at", "pk")
        )

        if approved:
            self.message_user(
                request, f"Approved {len(approved)} jokes.", messages.SUCCESS
            )

        if conflicts:
            rows = format_html_join(
                "",
                '<li>Submission <a href="{}">#{}</a> "{}": {}</li>',
                (
                    (
                        reverse("admin:jokes_submittedjoke_change", args=[sub.pk]),
                        sub.pk,
                        _short(sub.text),
                        _match_link(match),
                    )
                    for sub, match in conflicts
                ),
            )
            self.message_user(
                request,
                format_html(
                    "{} submissions kept open because they are too similar:<ul>{}</ul>",
                    len(conflicts),
                    rows,
                ),
                messages.WARNING,
            )
