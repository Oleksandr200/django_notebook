from django.contrib import admin
from .models import Category, Note


# Register your models here.
class NoteAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "text",
        "category",
        "created_at",
    )
    list_filter = ("category",)


admin.site.register(Note, NoteAdmin)


class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)


admin.site.register(Category, CategoryAdmin)
