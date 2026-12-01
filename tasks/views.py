from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .forms import TaskForm
from .models import Task


def index(request):
    return render(request, "tasks/index.html")


@login_required
def task_list(request):
    tasks = Task.objects.filter(owner=request.user).order_by(
        "completed", "-date_added", "-pk",
    )
    return render(request, "tasks/list.html", {
        "tasks": tasks, "now": timezone.now(),
    })


@login_required
def new_task(request):
    form = TaskForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.owner = request.user
        task.save()
        return redirect("tasks:list")
    return render(request, "form.html", {
        "form": form, "heading": "Новая задача", "submit": "Создать",
    })


@login_required
def edit_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    form = TaskForm(
        request.POST if request.method == "POST" else None, instance=task,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("tasks:list")
    return render(request, "form.html", {
        "form": form,
        "heading": "Редактирование задачи",
        "submit": "Сохранить",
    })


@login_required
@require_http_methods(["GET", "POST"])
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    if request.method == "POST":
        task.delete()
        return redirect("tasks:list")
    return render(request, "tasks/delete.html", {"task": task})


@login_required
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    task.completed = not task.completed
    task.save(update_fields=["completed"])
    return redirect("tasks:list")
