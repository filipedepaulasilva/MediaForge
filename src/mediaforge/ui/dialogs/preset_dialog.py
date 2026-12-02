"""Dialogo de criacao e gerenciamento de presets personalizados."""

from __future__ import annotations

import uuid
from typing import Any

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.errors import ValidationError
from mediaforge.core.presets import ConversionPreset
from mediaforge.services.app_context import AppContext


class PresetManagerDialog(QDialog):
    """Permite criar, editar e excluir presets personalizados (mantendo embutidos protegidos)."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self.setWindowTitle("Gerenciar Presets Personalizados")
        self.resize(620, 440)

        root = QVBoxLayout(self)
        body = QHBoxLayout()

        # Lista de presets existentes
        left = QVBoxLayout()
        left.addWidget(QLabel("Presets salvos:"))
        self.list_widget = QListWidget()
        left.addWidget(self.list_widget)
        self.delete_btn = QPushButton("Excluir selecionado")
        self.delete_btn.setObjectName("DangerButton")
        left.addWidget(self.delete_btn)
        body.addLayout(left, stretch=1)

        # Formulario de novo/editar preset
        right = QVBoxLayout()
        right.addWidget(QLabel("Novo preset personalizado:"))
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Ex.: Meu Vídeo 720p Compacto")
        self.cat_combo = QComboBox()
        self.cat_combo.addItems(["video", "audio", "image"])
        self.fmt_edit = QLineEdit("mp4")
        self.desc_edit = QLineEdit()
        self.desc_edit.setPlaceholderText("Descrição breve do objetivo do preset")
        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(1, 320)
        self.quality_spin.setValue(23)
        self.quality_spin.setToolTip("Vídeo: CRF (14-32) | Áudio: bitrate kbps | Imagem: qualidade (1-100)")
        self.max_dim_spin = QSpinBox()
        self.max_dim_spin.setRange(0, 7680)
        self.max_dim_spin.setValue(0)
        self.max_dim_spin.setSpecialValueText("Original")

        form.addRow("Nome:", self.name_edit)
        form.addRow("Categoria:", self.cat_combo)
        form.addRow("Formato destino:", self.fmt_edit)
        form.addRow("Descrição:", self.desc_edit)
        form.addRow("Qualidade / Bitrate / CRF:", self.quality_spin)
        form.addRow("Altura/Largura máx. (px):", self.max_dim_spin)
        right.addLayout(form)

        self.save_btn = QPushButton("Salvar preset")
        self.save_btn.setObjectName("PrimaryButton")
        right.addWidget(self.save_btn)
        right.addStretch(1)
        body.addLayout(right, stretch=1)
        root.addLayout(body)

        close_row = QHBoxLayout()
        close_row.addStretch(1)
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(self.accept)
        close_row.addWidget(close_btn)
        root.addLayout(close_row)

        self.save_btn.clicked.connect(self._save_preset)
        self.delete_btn.clicked.connect(self._delete_selected)
        self._reload_list()

    def _reload_list(self) -> None:
        self.list_widget.clear()
        for preset in self._ctx.preset_repo.list_all():
            tag = "[Embutido]" if preset.builtin else "[Personalizado]"
            item = QListWidgetItem(f"{tag} {preset.name} ({preset.category} → {preset.target_format.upper()})")
            item.setData(256, preset.preset_id)
            item.setData(257, preset.builtin)
            self.list_widget.addItem(item)

    def _save_preset(self) -> None:
        cat = self.cat_combo.currentText()
        fmt = self.fmt_edit.text().strip().lstrip(".").lower()
        opts: dict[str, Any] = {}
        val = self.quality_spin.value()
        dim = self.max_dim_spin.value()
        if cat == "video":
            opts["crf"] = max(14, min(35, val))
            if dim > 0:
                opts["max_height"] = dim
        elif cat == "audio":
            opts["audio_bitrate_kbps"] = max(32, min(320, val))
        elif cat == "image":
            opts["quality"] = max(10, min(100, val))
            if dim > 0:
                opts["max_width"] = dim

        try:
            self._ctx.preset_repo.save_custom(
                ConversionPreset(
                    preset_id=f"custom_{uuid.uuid4().hex[:8]}",
                    name=self.name_edit.text().strip(),
                    category=cat,
                    target_format=fmt,
                    description=self.desc_edit.text().strip(),
                    options=opts,
                    builtin=False,
                )
            )
            self.name_edit.clear()
            self.desc_edit.clear()
            self._reload_list()
        except ValidationError as exc:
            QMessageBox.warning(self, "Preset inválido", exc.user_message)

    def _delete_selected(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        if bool(item.data(257)):
            QMessageBox.information(self, "Aviso", "Presets embutidos não podem ser excluídos.")
            return
        preset_id = str(item.data(256))
        self._ctx.preset_repo.delete_custom(preset_id)
        self._reload_list()
