import threading
import flet as ft
from services.ollama import analyze_symptoms, DEFAULT_HOST, DEFAULT_MODEL


def main(page: ft.Page):
    page.title = "Symptom Checker"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 24
    page.scroll = ft.ScrollMode.AUTO

    # ── App state ────────────────────────────────────────────────────────────
    ollama_host = DEFAULT_HOST
    ollama_model = DEFAULT_MODEL

    # ── Settings dialog ──────────────────────────────────────────────────────
    host_field = ft.TextField(
        label="Ollama Host IP",
        value=ollama_host,
        hint_text="e.g. 192.168.1.50  (use localhost for desktop)",
        border_radius=8,
        expand=True,
    )

    model_field = ft.TextField(
        label="Model",
        value=ollama_model,
        hint_text="e.g. gpt-oss:20b, llama3.2, mistral",
        border_radius=8,
        expand=True,
    )

    def save_settings(e):
        nonlocal ollama_host, ollama_model
        host_value = host_field.value.strip()
        model_value = model_field.value.strip()
        if host_value:
            ollama_host = host_value
        if model_value:
            ollama_model = model_value
        settings_dialog.open = False
        page.update()
        page.snack_bar = ft.SnackBar(
            content=ft.Text(f"Saved — host: {ollama_host}  |  model: {ollama_model}"),
            bgcolor=ft.Colors.BLUE_700,
        )
        page.snack_bar.open = True
        page.update()

    def cancel_settings(e):
        host_field.value = ollama_host
        model_field.value = ollama_model
        settings_dialog.open = False
        page.update()

    settings_dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Ollama Settings"),
        content=ft.Column(
            [
                ft.Text(
                    "Set the IP address of the machine running Ollama.\n"
                    "Use 'localhost' when running on the same device.",
                    size=13,
                    color=ft.Colors.GREY_600,
                ),
                ft.Row([host_field], spacing=8),
                ft.Row([model_field], spacing=8),
                ft.Text(
                    "To allow remote connections, start Ollama with:\n"
                    "  $env:OLLAMA_HOST=\"0.0.0.0\"; ollama serve",
                    size=11,
                    color=ft.Colors.GREY_500,
                    italic=True,
                ),
            ],
            spacing=14,
            tight=True,
        ),
        actions=[
            ft.TextButton("Cancel", on_click=cancel_settings),
            ft.Button(
                "Save",
                on_click=save_settings,
                style=ft.ButtonStyle(
                    bgcolor=ft.Colors.BLUE_700,
                    color=ft.Colors.WHITE,
                ),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )

    def open_settings(e):
        host_field.value = ollama_host
        model_field.value = ollama_model
        settings_dialog.open = True
        page.update()

    # ── Header ───────────────────────────────────────────────────────────────
    header = ft.Row(
        [
            ft.Column(
                [
                    ft.Text("Symptom Checker", size=28, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Describe what you're feeling and get triage guidance.",
                        size=13,
                        color=ft.Colors.GREY_600,
                    ),
                ],
                spacing=2,
                expand=True,
            ),
            ft.IconButton(
                icon=ft.Icons.SETTINGS_OUTLINED,
                tooltip="Ollama Settings",
                on_click=open_settings,
                icon_color=ft.Colors.GREY_600,
            ),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )

    # ── Input ────────────────────────────────────────────────────────────────
    symptoms_field = ft.TextField(
        label="Your symptoms",
        multiline=True,
        min_lines=4,
        max_lines=8,
        hint_text="e.g. I have a headache, fever of 101 °F, and a sore throat since yesterday...",
        border_radius=10,
    )

    # ── Result card (hidden until response arrives) ──────────────────────────
    result_card = ft.Container(visible=False, border_radius=12, padding=16)

    # ── Loading indicator ────────────────────────────────────────────────────
    loading_row = ft.Row(
        [
            ft.ProgressRing(width=20, height=20, stroke_width=2),
            ft.Text("Analyzing symptoms…", color=ft.Colors.GREY_600, size=13),
        ],
        visible=False,
        spacing=10,
    )

    def show_result(text: str, needs_doctor: bool):
        if needs_doctor:
            bg = ft.Colors.RED_50
            border_color = ft.Colors.RED_300
            icon_name = ft.Icons.LOCAL_HOSPITAL_ROUNDED
            icon_color = ft.Colors.RED_700
        else:
            bg = ft.Colors.GREEN_50
            border_color = ft.Colors.GREEN_300
            icon_name = ft.Icons.HOME_ROUNDED
            icon_color = ft.Colors.GREEN_700

        result_card.bgcolor = bg
        result_card.border = ft.Border.all(1.5, border_color)
        result_card.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(icon_name, color=icon_color, size=22),
                        ft.Text("Recommendation", weight=ft.FontWeight.BOLD, size=15),
                    ],
                    spacing=8,
                ),
                ft.Text(text, size=13, selectable=True),
            ],
            spacing=10,
        )
        result_card.visible = True

    def show_error(message: str):
        result_card.bgcolor = ft.Colors.ORANGE_50
        result_card.border = ft.Border.all(1.5, ft.Colors.ORANGE_300)
        result_card.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.ORANGE_700, size=22),
                        ft.Text("Error", weight=ft.FontWeight.BOLD, size=15),
                    ],
                    spacing=8,
                ),
                ft.Text(message, size=13, selectable=True),
            ],
            spacing=10,
        )
        result_card.visible = True

    def on_submit(e):
        symptoms = symptoms_field.value.strip()
        if not symptoms:
            page.snack_bar = ft.SnackBar(
                content=ft.Text("Please describe your symptoms before submitting."),
                bgcolor=ft.Colors.ORANGE_700,
            )
            page.snack_bar.open = True
            page.update()
            return

        result_card.visible = False
        loading_row.visible = True
        submit_btn.disabled = True
        page.update()

        def run():
            try:
                text, needs_doctor = analyze_symptoms(symptoms, host=ollama_host, model=ollama_model)
                show_result(text, needs_doctor)
            except Exception as exc:
                show_error(str(exc))
            finally:
                loading_row.visible = False
                submit_btn.disabled = False
                page.update()

        threading.Thread(target=run, daemon=True).start()

    # ── Submit button ────────────────────────────────────────────────────────
    submit_btn = ft.Button(
        "Check Symptoms",
        icon=ft.Icons.SEARCH_ROUNDED,
        on_click=on_submit,
        style=ft.ButtonStyle(
            bgcolor=ft.Colors.BLUE_700,
            color=ft.Colors.WHITE,
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding.symmetric(horizontal=24, vertical=14),
        ),
    )

    # ── Disclaimer ───────────────────────────────────────────────────────────
    disclaimer = ft.Text(
        "This app is not a substitute for professional medical advice, diagnosis, or treatment.",
        size=11,
        color=ft.Colors.GREY_400,
        italic=True,
        text_align=ft.TextAlign.CENTER,
    )

    # ── Layout ───────────────────────────────────────────────────────────────
    page.overlay.append(settings_dialog)
    page.add(
        ft.Column(
            [
                header,
                ft.Divider(height=20),
                symptoms_field,
                ft.Row([submit_btn], alignment=ft.MainAxisAlignment.START),
                loading_row,
                result_card,
                ft.Divider(height=30),
                disclaimer,
            ],
            spacing=16,
            expand=True,
        )
    )


ft.run(main)
