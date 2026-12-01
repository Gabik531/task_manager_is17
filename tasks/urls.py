from django.urls import path

from . import views

app_name = "tasks"
urlpatterns = [
    path("", views.index, name="index"),
    path("tasks/", views.task_list, name="list"),
    path("tasks/new/", views.new_task, name="new"),
    path("tasks/<int:task_id>/edit/", views.edit_task, name="edit"),
    path("tasks/<int:task_id>/delete/", views.delete_task, name="delete"),
    path("tasks/<int:task_id>/toggle/", views.toggle_task, name="toggle"),
]
