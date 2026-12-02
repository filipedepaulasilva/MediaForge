"""Presets predefinidos de video, audio e imagem do MediaForge."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ConversionPreset:
    """Configuracao reutilizavel para conversao ou compressao."""

    preset_id: str
    name: str
    category: str  # "video", "audio", "image"
    target_format: str
    description: str
    options: dict[str, Any] = field(default_factory=dict)
    builtin: bool = True
    disclaimer: str = (
        "Os resultados dependem da qualidade do arquivo original e do player de destino."
    )

    def to_dict(self) -> dict[str, Any]:
        """Serializa o preset para persistencia em JSON/SQLite."""
        return {
            "preset_id": self.preset_id,
            "name": self.name,
            "category": self.category,
            "target_format": self.target_format,
            "description": self.description,
            "options": dict(self.options),
            "builtin": self.builtin,
            "disclaimer": self.disclaimer,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ConversionPreset:
        """Reconstroi um preset a partir de dicionario persistido."""
        return cls(
            preset_id=str(data["preset_id"]),
            name=str(data["name"]),
            category=str(data["category"]),
            target_format=str(data["target_format"]),
            description=str(data.get("description", "")),
            options=dict(data.get("options", {})),
            builtin=bool(data.get("builtin", False)),
            disclaimer=str(
                data.get(
                    "disclaimer",
                    "Os resultados dependem da qualidade do arquivo original.",
                )
            ),
        )


BUILTIN_PRESETS: tuple[ConversionPreset, ...] = (
    # --- VIDEO (Seção 17) ---
    ConversionPreset(
        preset_id="video_mp4_compatible",
        name="MP4 compatível",
        category="video",
        target_format="mp4",
        description="H.264 + AAC em MP4 com faststart, voltado para ampla compatibilidade em players.",
        options={"video_codec": "h264", "audio_codec": "aac", "crf": 23, "audio_bitrate_kbps": 160, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_high_quality",
        name="Alta qualidade",
        category="video",
        target_format="mp4",
        description="Preserva resolução original com baixa compressão (CRF 18) e áudio 256 kbps.",
        options={"video_codec": "h264", "audio_codec": "aac", "crf": 18, "audio_bitrate_kbps": 256, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_small_file",
        name="Arquivo pequeno",
        category="video",
        target_format="mp4",
        description="Reduz tamanho para envio rápido (720p máx., CRF 28, áudio 128 kbps).",
        options={"video_codec": "h264", "audio_codec": "aac", "max_height": 720, "crf": 28, "audio_bitrate_kbps": 128, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_whatsapp",
        name="WhatsApp",
        category="video",
        target_format="mp4",
        description="MP4 H.264/AAC otimizado para compartilhamento em mensageiros (720p máx., 30 fps).",
        options={"video_codec": "h264", "audio_codec": "aac", "max_height": 720, "fps": 30, "crf": 26, "audio_bitrate_kbps": 128, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_instagram",
        name="Instagram",
        category="video",
        target_format="mp4",
        description="MP4 H.264/AAC até 1080p e 30 fps adequado para redes sociais.",
        options={"video_codec": "h264", "audio_codec": "aac", "max_height": 1080, "fps": 30, "crf": 21, "audio_bitrate_kbps": 160, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_youtube",
        name="YouTube",
        category="video",
        target_format="mp4",
        description="MP4 de alta taxa de bits (CRF 18, áudio AAC 256 kbps, faststart).",
        options={"video_codec": "h264", "audio_codec": "aac", "crf": 18, "audio_bitrate_kbps": 256, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_presentation",
        name="Apresentação",
        category="video",
        target_format="mp4",
        description="Equilíbrio entre nitidez de slides (1080p máx., 30 fps) e tamanho moderado.",
        options={"video_codec": "h264", "audio_codec": "aac", "max_height": 1080, "fps": 30, "crf": 22, "audio_bitrate_kbps": 160, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_projection",
        name="Projeção em telão",
        category="video",
        target_format="mp4",
        description="Alta fluidez e qualidade para reprodução local em projetores/telões (CRF 17).",
        options={"video_codec": "h264", "audio_codec": "aac", "crf": 17, "audio_bitrate_kbps": 320, "faststart": True},
    ),
    ConversionPreset(
        preset_id="video_archive",
        name="Arquivamento",
        category="video",
        target_format="mkv",
        description="Contêiner MKV preservando metadados e faixas com alta qualidade (CRF 16).",
        options={"video_codec": "h264", "audio_codec": "flac", "crf": 16, "preserve_metadata": True},
    ),
    # --- AUDIO (Seção 17) ---
    ConversionPreset(
        preset_id="audio_mp3_128",
        name="MP3 128 kbps",
        category="audio",
        target_format="mp3",
        description="Áudio compacto para voz e uso geral.",
        options={"audio_bitrate_kbps": 128, "sample_rate": 44100},
    ),
    ConversionPreset(
        preset_id="audio_mp3_192",
        name="MP3 192 kbps",
        category="audio",
        target_format="mp3",
        description="Bom equilíbrio entre tamanho e qualidade para música.",
        options={"audio_bitrate_kbps": 192, "sample_rate": 44100},
    ),
    ConversionPreset(
        preset_id="audio_mp3_320",
        name="MP3 320 kbps",
        category="audio",
        target_format="mp3",
        description="Máxima taxa de bits MP3 (não recupera detalhes de fontes já comprimidas).",
        options={"audio_bitrate_kbps": 320, "sample_rate": 44100},
    ),
    ConversionPreset(
        preset_id="audio_wav_production",
        name="WAV para produção musical",
        category="audio",
        target_format="wav",
        description="PCM não comprimido 48 kHz estéreo para DAWs e edição.",
        options={"sample_rate": 48000, "channels": 2},
    ),
    ConversionPreset(
        preset_id="audio_flac_lossless",
        name="FLAC sem perdas adicionais",
        category="audio",
        target_format="flac",
        description="Compressão sem perdas adicionais em relação à fonte.",
        options={"sample_rate": 44100, "preserve_metadata": True},
    ),
    ConversionPreset(
        preset_id="audio_podcast",
        name="Áudio para podcast",
        category="audio",
        target_format="mp3",
        description="Mono 96 kbps com normalização de volume (EBU R128).",
        options={"audio_bitrate_kbps": 96, "channels": 1, "sample_rate": 44100, "normalize": True},
    ),
    ConversionPreset(
        preset_id="audio_compact",
        name="Áudio compacto",
        category="audio",
        target_format="opus",
        description="Opus 64 kbps com alta eficiência para voz e compartilhamento.",
        options={"audio_bitrate_kbps": 64, "sample_rate": 48000},
    ),
    # --- IMAGEM (Seção 17) ---
    ConversionPreset(
        preset_id="image_high_quality",
        name="Alta qualidade",
        category="image",
        target_format="jpg",
        description="JPEG qualidade 92 mantendo dimensões originais.",
        options={"quality": 92, "fix_exif_orientation": True},
    ),
    ConversionPreset(
        preset_id="image_web",
        name="Imagem para web",
        category="image",
        target_format="webp",
        description="WebP qualidade 82, largura máxima 1920px e remoção de metadados EXIF.",
        options={"quality": 82, "max_width": 1920, "strip_exif": True, "fix_exif_orientation": True},
    ),
    ConversionPreset(
        preset_id="image_social",
        name="Imagem para redes sociais",
        category="image",
        target_format="jpg",
        description="JPEG qualidade 85, largura máxima 2048px e orientação corrigida.",
        options={"quality": 85, "max_width": 2048, "strip_exif": True, "fix_exif_orientation": True},
    ),
    ConversionPreset(
        preset_id="image_optimized",
        name="Imagem otimizada",
        category="image",
        target_format="webp",
        description="Foco em menor tamanho de arquivo (WebP qualidade 72, sem EXIF).",
        options={"quality": 72, "strip_exif": True, "fix_exif_orientation": True},
    ),
    ConversionPreset(
        preset_id="image_lossless",
        name="Conversão sem perdas",
        category="image",
        target_format="png",
        description="PNG sem perdas preservando transparência.",
        options={"optimize": True, "fix_exif_orientation": True},
    ),
    ConversionPreset(
        preset_id="image_windows_icon",
        name="Ícone Windows",
        category="image",
        target_format="ico",
        description="Gera ícone ICO multi-resolução (16, 24, 32, 48, 64, 128, 256 px).",
        options={"ico_sizes": [16, 24, 32, 48, 64, 128, 256]},
    ),
)


def get_builtin_presets(category: str | None = None) -> list[ConversionPreset]:
    """Retorna os presets embutidos filtrados opcionalmente por categoria."""
    if category is None:
        return list(BUILTIN_PRESETS)
    return [preset for preset in BUILTIN_PRESETS if preset.category == category]
