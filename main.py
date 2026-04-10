# -*- coding: utf-8 -*-
"""
main.py - Bot de Trading Jarvis Quotex PRO (REFECTORIZADO Y CORREGIDO)
------------------------------------------------------------------------
- Usa core_engine.py como backend principal.
- Carga configuración, calibración de colores y pesos del modelo.
- Inicializa módulos de riesgo, mouse, y bot.
- Totalmente corregido para la nueva estructura de carpetas.

CORRECCIÓN APLICADA (PUNTO A):
- Los imports de core.settings se mueven FUERA del try para evitar:
  "SyntaxError: expected 'except' or 'finally' block"

CORRECCIONES ADICIONALES:
- Fallback si ACTIONS viene vacío (evita "actions_list vacío" en models.py)
- Alinea cfg['model']['actions_list'] con el actions_list real para que core_engine use lo mismo
- pairs siempre se construye desde PAIRS_COORDS (no desde regiones)
"""

from __future__ import annotations

import logging
import sys
import os
from pathlib import Path
from typing import Dict, Any, List

import collections
import shutil
import json
from datetime import datetime

# ===============================================================
# FIX PARA TORCH — Se recomienda cambiar esta ruta por una variable de entorno.
# ===============================================================
TORCH_SITE = r"C:\users\roldan\appdata\local\programs\python\python310\lib\site-packages"
if TORCH_SITE not in sys.path and os.path.isdir(TORCH_SITE):
    sys.path.append(TORCH_SITE)

# ===============================================================
# LOGGER GLOBAL
# ===============================================================
if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

log = logging.getLogger("main")

# ===============================================================
# CONFIGURAR TESSERACT (robusto en Windows)
# ===============================================================
def _add_dir_to_path(dir_path: str) -> None:
    try:
        if not dir_path:
            return
        if os.path.isdir(dir_path) and dir_path not in os.environ.get("PATH", ""):
            os.environ["PATH"] += os.pathsep + dir_path
    except Exception:
        pass


# Directorios típicos donde se instala Tesseract en Windows
for _td in (
    r"C:\Program Files\Tesseract-OCR",
    r"C:\Program Files (x86)\Tesseract-OCR",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR"),
):
    _add_dir_to_path(_td)

os.environ["TORCHDYNAMO_DISABLE"] = "1"

# Nota: la validación estricta de Tesseract se hace luego de cargar CONFIG.
try:
    import pytesseract  # noqa: F401
except Exception as e:
    log.warning(f"[WARN] pytesseract no disponible: {e}")

# ===============================================================
# PATH DEL PROYECTO
# ===============================================================
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))  # permite importar "core"

# ===============================================================
# IMPORTS CRÍTICOS DE SETTINGS (FUERA DEL TRY)  ✅ PUNTO A
# ===============================================================
from core.settings import (
    CONFIG,
    MODEL_DIMS,
    ACTIONS,
    PAIRS_COORDS,
    AUTO_EXPIRATIONS,
    MANUAL_EXPIRATIONS,
)


# ===============================================================
# PRECHECKS (OCR/UI) - fallar temprano y con mensaje claro
# (Se ejecutan dentro de main() para evitar sys.exit al importar el módulo.)
# ===============================================================
def run_prechecks(cfg: Dict[str, Any]) -> None:
    """Valida dependencias críticas (Tesseract y control UI).

    - No hace OCR de resultado aquí; solo verifica disponibilidad y configuración.
    - Levanta excepción si algo crítico no está disponible.
    """
    # 1) Tesseract / pytesseract
    try:
        from core.utils import configure_tesseract
        configure_tesseract(
            tesseract_cmd=cfg.get("tesseract_cmd") or None,
            search_paths=cfg.get("tesseract_search_paths") or None,
            strict=bool(cfg.get("tesseract_strict", True)),
        )
    except (ModuleNotFoundError, ImportError) as e:
        # Dependencia faltante (p.ej. mss/opencv/pytesseract).
        log.critical(f"[CRITICAL] Dependencia faltante para OCR/visión: {e}")
        log.critical("Solución: dentro del venv instala dependencias: pip install -r requirements.txt")
        raise
    except Exception as e:
        log.critical(f"[CRITICAL] Tesseract no disponible o mal configurado: {e}")
        log.critical("Solución: instala Tesseract OCR (Windows) y/o define CONFIG['tesseract_cmd'] o env TESSERACT_CMD.")
        raise

    # 2) UI preflight (pyautogui). Se puede omitir en dry_run.
    try:
        if not bool(cfg.get("dry_run", False)):
            from core.inputs import preflight_ui
            preflight_ui(strict=bool(cfg.get("ui_strict", True)))
    except (ModuleNotFoundError, ImportError) as e:
        log.critical(f"[CRITICAL] Dependencia faltante para UI/inputs: {e}")
        log.critical("Solución: dentro del venv instala dependencias: pip install -r requirements.txt")
        raise
    except Exception as e:
        log.critical(f"[CRITICAL] UI no disponible (pyautogui): {e}")
        log.critical("Solución: ejecuta con pantalla desbloqueada y ventana visible; evita UAC/bloqueos.")
        raise

# ===============================================================
# IMPORTAR MÓDULOS DEL BOT
# ===============================================================
try:
    import torch
    from core.core_engine import AITradingBotPRO
    from core.models import AdvancedTradingNet
    from core.utils import initialize_capture_system, initialize_dynamic_vision
    from core.inputs import MouseController
    from core.color_calibrator import auto_calibrate_colors_safe
    import core.risk_management
    from core.risk_management import RiskManager, PositionSizer, ProfitLock, TrainingController

    log.info("[IMPORT] Todos los módulos internos cargados correctamente.")
except ImportError as e:
    log.critical(f"[IMPORT ERROR] Fallo al importar un módulo del 'core': {e}", exc_info=True)
    sys.exit(1)
except Exception as e:
    log.critical(f"[IMPORT ERROR] {e}", exc_info=True)
    sys.exit(1)

# ===============================================================
# ARCHIVOS INTERNOS DEL PROYECTO
# ===============================================================
MODEL_DIR = project_root / "core"
WEIGHTS_PATH = MODEL_DIR / "modelo_pesos_final.pth"
CHECKPOINTS_DIR = project_root / "checkpoints"
DEFAULT_CKPT_PATH = CHECKPOINTS_DIR / "default.pth"

CALIBRATION_CACHE = project_root / "config" / "calibracion_colores_cache.json"
REGIONS_CACHE = project_root / "config" / "regiones_dinamicas_cache.json"

# ===============================================================
# UTILS
# ===============================================================
def _normalize_legacy_cli_args(argv: List[str] | None) -> List[str]:
    """Normaliza variantes de CLI usadas en nombres de .bat o comandos manuales.

    Ejemplos soportados:
      - train-- demo-- default
      - train demo explain
      - noexplain / no-explain
    """
    raw_args = list(argv or [])
    normalized: List[str] = []
    changes: List[str] = []

    alias_map = {
        "train": "--train",
        "--train": "--train",
        "train--": "--train",
        "real": "--real",
        "--real": "--real",
        "real--": "--real",
        "demo": "--demo",
        "--demo": "--demo",
        "demo--": "--demo",
        "live": "--live",
        "--live": "--live",
        "live--": "--live",
        "explain": "--explain",
        "--explain": "--explain",
        "explain--": "--explain",
        "noexplain": "--no-explain",
        "no-explain": "--no-explain",
        "--no-explain": "--no-explain",
        "noexplain--": "--no-explain",
        "no-explain--": "--no-explain",
    }
    ignored_tokens = {
        "default",
        "default--",
        "--default",
        "auto",
        "auto--",
        "--auto",
    }

    for token in raw_args:
        current = str(token).strip()
        lowered = current.lower()

        if lowered in ignored_tokens:
            changes.append(f"{current} -> (sin efecto)")
            continue

        replacement = alias_map.get(lowered)
        if replacement is not None:
            normalized.append(replacement)
            if replacement != current:
                changes.append(f"{current} -> {replacement}")
            continue

        if lowered.endswith("--") and len(lowered) > 2:
            guessed = f"--{lowered[:-2].replace('_', '-')}"
            normalized.append(guessed)
            changes.append(f"{current} -> {guessed}")
            continue

        normalized.append(current)

    if changes:
        log.info("[CLI] Argumentos normalizados: %s", ", ".join(changes))

    return normalized


def _apply_vision_runtime_policy(cfg: Dict[str, Any]) -> None:
    """Aplica una politica de vision conservadora segun hardware y etapa.

    No fuerza resoluciones agresivas en CPU. En esta PC actual, la politica
    debe mantener el chart completo en 480 y preparar metadatos para una rama
    secundaria ligera de velas/microestructura cuando exista.
    """
    try:
        if not isinstance(cfg, dict):
            return
        vcfg = cfg.setdefault("vision", {})
        if not isinstance(vcfg, dict):
            vcfg = {}
            cfg["vision"] = vcfg
        if not bool(vcfg.get("runtime_policy_enabled", True)):
            return

        use_gpu = bool(cfg.get("use_gpu", True))
        cuda_ok = bool(torch.cuda.is_available())
        cuda_active = bool(use_gpu and cuda_ok)
        hardware_tier = "cuda" if cuda_active else "cpu"

        cpu_full = int(vcfg.get("cpu_full_chart_size", 480) or 480)
        cuda_full = int(vcfg.get("cuda_full_chart_size", 720) or 720)
        cpu_branch = int(vcfg.get("cpu_recent_candles_branch_size", 320) or 320)
        cuda_branch = int(vcfg.get("cuda_recent_candles_branch_size", 384) or 384)
        requested_stage = str(vcfg.get("evolution_stage", "stable_cpu") or "stable_cpu")
        stage_profiles = {
            "stable_cpu": {"full": cpu_full, "branch": cpu_branch, "precision": "medium", "branch_enabled": True, "multiscale": False},
            "cpu_dual_focus": {"full": cpu_full, "branch": max(cpu_branch, 320), "precision": "medium", "branch_enabled": True, "multiscale": True},
            "cuda_stable": {"full": cuda_full, "branch": cuda_branch, "precision": "high", "branch_enabled": True, "multiscale": True},
            "cuda_advanced": {"full": max(cuda_full, 960), "branch": max(cuda_branch, 448), "precision": "very_high", "branch_enabled": True, "multiscale": True},
        }
        requested_profile = dict(stage_profiles.get(requested_stage, stage_profiles["stable_cpu"]))

        if cuda_active:
            full_size = int(max(480, min(int(requested_profile.get("full", cuda_full) or cuda_full), 1080)))
            branch_size = int(max(256, min(int(requested_profile.get("branch", cuda_branch) or cuda_branch), 512)))
            actual_stage = requested_stage if requested_stage not in ("", "stable_cpu") else ("cuda_advanced" if full_size >= 1080 else "cuda_stable")
            policy_reason = "cuda_profile"
            hardware_cap_applied = bool(
                full_size != int(requested_profile.get("full", cuda_full) or cuda_full)
                or branch_size != int(requested_profile.get("branch", cuda_branch) or cuda_branch)
            )
        else:
            full_size = int(max(320, min(int(requested_profile.get("full", cpu_full) or cpu_full), 480)))
            branch_size = int(max(224, min(int(requested_profile.get("branch", cpu_branch) or cpu_branch), 320)))
            actual_stage = requested_stage if requested_stage in {"stable_cpu", "cpu_dual_focus"} else "stable_cpu"
            policy_reason = "cpu_stable_profile"
            hardware_cap_applied = bool(
                full_size != int(requested_profile.get("full", cpu_full) or cpu_full)
                or branch_size != int(requested_profile.get("branch", cpu_branch) or cpu_branch)
                or requested_stage not in {"stable_cpu", "cpu_dual_focus"}
            )

        cfg["cnn_input_img_size"] = [full_size, full_size]
        vcfg["runtime_profile"] = {
            "hardware_tier": hardware_tier,
            "cuda_active": bool(cuda_active),
            "full_chart_size": int(full_size),
            "recent_candles_branch_size": int(branch_size),
            "policy_reason": str(policy_reason),
            "requested_stage": str(requested_stage),
            "vision_stage": str(actual_stage),
            "hardware_cap_applied": bool(hardware_cap_applied),
            "branch_enabled": bool(requested_profile.get("branch_enabled", True)),
            "multi_scale_hint": bool(requested_profile.get("multiscale", False)),
            "precision_level": str(requested_profile.get("precision", "medium")),
            "hardware_cap_reason": "cpu_cap" if (not cuda_active and bool(hardware_cap_applied)) else ("gpu_cap" if bool(hardware_cap_applied) else "none"),
        }
        log.info(
            f"[VISION_POLICY] tier={hardware_tier} | full={full_size}px | recent_branch={branch_size}px | "
            f"cuda_active={cuda_active} | stage={actual_stage} | cap={hardware_cap_applied}"
        )
    except Exception as e:
        log.debug(f"[VISION_POLICY] omitido: {e}")


def parse_args(argv: List[str] | None = None):
    import argparse
    parser = argparse.ArgumentParser("Jarvis Quotex Bot PRO")

    # Modo de ejecución del modelo:
    # - --train: entrena/actualiza política (DEMO recomendado).
    # - --real: modo operación/evaluación (inferencia con pesos).
    parser.add_argument("--train", action="store_true", help="Activa el modo de entrenamiento.")
    parser.add_argument("--real", action="store_true", help="Fuerza modo de operación/evaluación (sin entrenamiento).")

    # Modo de cuenta UI (Quotex): DEMO / REAL. Esto NO es lo mismo que --real.
    acct = parser.add_mutually_exclusive_group()
    acct.add_argument("--demo", action="store_true", help="Fuerza operar en Cuenta DEMO (por OCR/UI).")
    acct.add_argument("--live", action="store_true", help="Fuerza operar en Cuenta REAL (por OCR/UI).")

    parser.add_argument("--explain", action="store_true",
                        help="Activa modo explicación humano (Conclusión/Evidencias/Riesgos/Expiración/Paciencia).")
    parser.add_argument("--no-explain", action="store_true",
                        help="Desactiva modo explicación humano.")

    # Entrenamiento/evaluación sano (nuevo)
    parser.add_argument("--warmup", type=int, default=128,
                        help="Trades mínimos en replay buffer antes de entrenar (default: 128).")
    parser.add_argument("--release-every", type=int, default=500,
                        help="Cada cuántos trades (lifetime) guardar snapshot release en core/modelo_pesos_final.pth (default: 500).")
    parser.add_argument("--replay-save-every", type=int, default=5,
                        help="Cada cuántos trades (lifetime) persistir replay buffer a disco (default: 5).")
    parser.add_argument("--replay-path", type=str, default=str(Path('checkpoints') / 'replay_buffer.pkl'),
                        help="Ruta del replay buffer persistente (default: checkpoints/replay_buffer.pkl).")
    parser.add_argument("--no-replay-persist", action="store_true",
                        help="Desactiva la persistencia del replay buffer (solo RAM).")
    parser.add_argument("--max-session-trades", type=int, default=None,
                        help="Sobrescribe trading.max_session_trades para esta ejecución. "
                             "El corte de sesión usa el conteo configurado por trading.session_trade_limit_basis.")

    parser.add_argument("--build-lmta-knowledge", action="store_true",
                        help="Construye/actualiza el rulebook LMTA desde videos/transcripciones y termina.")
    parser.add_argument("--lmta-channel-id", type=str, default="UCh0jozJEOWnkTAe-6l_Aj5g",
                        help="Canal de YouTube a usar para la ingesta LMTA.")
    parser.add_argument("--lmta-max-videos", type=int, default=20,
                        help="Cantidad mÃ¡xima de videos a procesar en la ingesta LMTA.")
    parser.add_argument("--lmta-video-ids", type=str, default="",
                        help="Lista opcional separada por comas de video IDs concretos para la ingesta LMTA.")
    parser.add_argument("--lmta-output-dir", type=str, default=str(project_root / "dataset_realtime" / "knowledge" / "lmta"),
                        help="Directorio de salida para artefactos del pipeline LMTA.")
    parser.add_argument("--lmta-force-refresh", action="store_true",
                        help="Ignora cachÃ©s locales y vuelve a intentar descargar transcripciones LMTA.")

    normalized_argv = _normalize_legacy_cli_args(sys.argv[1:] if argv is None else argv)
    return parser.parse_args(normalized_argv)



def cleanup_training(cfg: dict | None = None):
    startup_cfg = {}
    try:
        startup_cfg = dict((cfg or {}).get("startup") or {})
    except Exception:
        startup_cfg = {}

    cleanup_color_cache = bool(startup_cfg.get("cleanup_color_cache_on_train", False))
    cleanup_regions_cache = bool(startup_cfg.get("cleanup_regions_cache_on_train", False))

    targets = [
        (CALIBRATION_CACHE, cleanup_color_cache, "color_cache"),
        (REGIONS_CACHE, cleanup_regions_cache, "dynamic_regions_cache"),
    ]
    for f, enabled, label in targets:
        if not enabled:
            if f.exists():
                log.info(f"[CLEANUP] Conservando cache ({label}): {f}")
            continue
        if f.exists():
            try:
                os.remove(f)
                log.info(f"[CLEANUP] Borrado: {f}")
            except Exception as e:
                log.error(f"[CLEANUP ERROR] Error al borrar {f}: {e}")


def build_actions_fallback() -> List[str]:
    """Fallback seguro si settings.ACTIONS viene vacío."""
    actions: List[str] = ["WAIT"]

    auto_exps = (
        list(AUTO_EXPIRATIONS)
        if isinstance(AUTO_EXPIRATIONS, (list, tuple)) and AUTO_EXPIRATIONS
        else [5, 10, 15, 30, 60, 120, 300, 600, 900]
    )
    manual_exps = (
        list(MANUAL_EXPIRATIONS)
        if isinstance(MANUAL_EXPIRATIONS, (list, tuple)) and MANUAL_EXPIRATIONS
        else [180, 240, 360, 420, 480, 540, 660, 720, 780, 840]
    )

    for exp in auto_exps:
        exp = int(exp)
        actions.append(f"CALL_{exp}s")
        actions.append(f"PUT_{exp}s")

    for exp in manual_exps:
        exp = int(exp)
        actions.append(f"CALL_{exp}s")
        actions.append(f"PUT_{exp}s")

    # quitar duplicados manteniendo orden
    seen = set()
    actions = [a for a in actions if not (a in seen or seen.add(a))]
    return actions


def _is_valid_torch_weights(path: Path) -> bool:
    """Evita propagar un .pth corrupto desde checkpoints/ hacia core/.

    Acepta:
      - state_dict (OrderedDict / dict)
      - checkpoint dict con 'model_state_dict'
    """
    try:
        import torch
    except Exception:
        return False

    try:
        obj = torch.load(str(path), map_location="cpu")
        if isinstance(obj, (collections.OrderedDict, dict)):
            # Si es checkpoint, puede tener model_state_dict.
            if isinstance(obj, dict) and ("model_state_dict" in obj):
                msd = obj.get("model_state_dict")
                return isinstance(msd, (collections.OrderedDict, dict))
            return True
        return False
    except Exception:
        return False




def _now_tag() -> str:
    """Timestamp compacto para nombres de archivo: YYYYMMDD_HHMM."""
    try:
        return datetime.now().strftime("%Y%m%d_%H%M")
    except Exception:
        return "unknown"


def _safe_read_training_progress(progress_path: Path) -> dict:
    """Lee checkpoints/training_progress.json si existe (best-effort)."""
    try:
        if progress_path.exists():
            return json.loads(progress_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return {}


def _atomic_copy(src: Path, dst: Path) -> None:
    """Copia atómica (tmp + replace) para evitar archivos corruptos en cortes."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    shutil.copy2(str(src), str(tmp))
    os.replace(str(tmp), str(dst))


def _make_unique_version_path(releases_dir: Path, base_stem: str, tag: str) -> Path:
    """Evita colisiones si se guarda más de una vez por minuto."""
    p = releases_dir / f"{base_stem}_{tag}.pth"
    if not p.exists():
        return p
    for i in range(1, 1000):
        pi = releases_dir / f"{base_stem}_{tag}_{i:02d}.pth"
        if not pi.exists():
            return pi
    return releases_dir / f"{base_stem}_{tag}_{int(datetime.now().timestamp())}.pth"


def _append_release_manifest_entry(releases_dir: Path, entry: dict, *, log: logging.Logger) -> None:
    """Actualiza core/releases/releases_index.json (append) de forma atómica."""
    try:
        releases_dir.mkdir(parents=True, exist_ok=True)
        manifest = releases_dir / "releases_index.json"

        data: list[dict] = []
        if manifest.exists():
            try:
                raw = manifest.read_text(encoding="utf-8").strip()
                if raw:
                    parsed = json.loads(raw)
                    if isinstance(parsed, list):
                        data = parsed
                    elif isinstance(parsed, dict) and isinstance(parsed.get("releases"), list):
                        data = parsed["releases"]
            except Exception:
                data = []

        if isinstance(entry, dict):
            data.append(entry)

        tmp = manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(str(tmp), str(manifest))

        log.info(f"[RELEASE] Manifest actualizado → {manifest}")
    except Exception as e:
        try:
            log.warning(f"[RELEASE] No se pudo actualizar manifest: {e}")
        except Exception:
            pass


def _create_versioned_release_and_manifest(
    release_path: Path,
    *,
    source: str,
    default_ckpt: Path | None = None,
    log: logging.Logger,
) -> None:
    """Crea un release versionado en core/releases/ y actualiza manifest.

    Habilita rollback manual:
      - Copiar core/releases/modelo_pesos_final_YYYYMMDD_HHMM.pth
      - Sobre-escribir core/modelo_pesos_final.pth
    """
    try:
        if not release_path.exists():
            return

        releases_dir = release_path.parent / "releases"
        tag = _now_tag()
        version_path = _make_unique_version_path(releases_dir, release_path.stem, tag)

        _atomic_copy(release_path, version_path)

        progress = _safe_read_training_progress(Path("checkpoints") / "training_progress.json")
        total_trades_lifetime = progress.get("total_trades_lifetime", None)

        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "file": str(version_path).replace("\\", "/"),
            "release_path": str(release_path).replace("\\", "/"),
            "source": str(source),
            "total_trades_lifetime": total_trades_lifetime,
            "session_trades": None,
            "winrate_recent": None,
            "payout_avg": None,
            "drawdown_pct": None,
            "consecutive_losses": None,
            "git_commit": None,
        }

        if default_ckpt is not None:
            try:
                entry["synced_from"] = str(default_ckpt).replace("\\", "/")
                entry["default_mtime"] = float(default_ckpt.stat().st_mtime)
            except Exception:
                pass

        _append_release_manifest_entry(releases_dir, entry, log=log)
        log.info(f"[RELEASE] Release versionado guardado → {version_path}")
    except Exception as e:
        try:
            log.warning(f"[RELEASE] No se pudo crear release versionado/manifest: {e}")
        except Exception:
            pass

def _sync_release_from_default(default_ckpt: Path, release_path: Path, *, log: logging.Logger) -> None:
    """Mantiene core/modelo_pesos_final.pth siempre alineado con checkpoints/default.pth.

    Regla:
      - Si default.pth existe y es más nuevo que modelo_pesos_final.pth (o el release no existe),
        se copia de forma atómica y se sobreescribe el release.
      - Si default.pth parece corrupto, NO se copia.
    """
    try:
        if not default_ckpt.exists():
            return

        needs_copy = (not release_path.exists())
        if not needs_copy:
            try:
                needs_copy = default_ckpt.stat().st_mtime > (release_path.stat().st_mtime + 1.0)
            except Exception:
                needs_copy = True

        if not needs_copy:
            return

        if not _is_valid_torch_weights(default_ckpt):
            log.warning(
                f"[WEIGHTS] No se sincroniza release: default.pth parece corrupto o ilegible → {default_ckpt}"
            )
            return

        release_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = release_path.with_suffix(release_path.suffix + ".tmp")
        shutil.copy2(str(default_ckpt), str(tmp))
        os.replace(str(tmp), str(release_path))
        log.info(f"[WEIGHTS] Release sincronizado desde default.pth → {release_path}")
        # Versionado + manifest (permite rollback manual)
        _create_versioned_release_and_manifest(
            release_path,
            source="sync_default_to_release",
            default_ckpt=default_ckpt,
            log=log,
        )
    except Exception as e:
        log.warning(f"[WEIGHTS] No se pudo sincronizar release desde default.pth: {e}")


# ===============================================================
# MAIN
# ===============================================================
def main():
    args = parse_args()

    if bool(getattr(args, "build_lmta_knowledge", False)):
        try:
            from core.lmta_pipeline import run_lmta_pipeline
        except Exception as e:
            log.critical(f"[LMTA] No se pudo importar el pipeline LMTA: {e}", exc_info=True)
            sys.exit(1)

        raw_video_ids = str(getattr(args, "lmta_video_ids", "") or "")
        video_ids = [v.strip() for v in raw_video_ids.split(",") if v.strip()]

        try:
            result = run_lmta_pipeline(
                channel_id=str(getattr(args, "lmta_channel_id", "UCh0jozJEOWnkTAe-6l_Aj5g") or "UCh0jozJEOWnkTAe-6l_Aj5g"),
                max_videos=int(getattr(args, "lmta_max_videos", 20) or 20),
                output_dir=str(getattr(args, "lmta_output_dir", str(project_root / "dataset_realtime" / "knowledge" / "lmta")) or str(project_root / "dataset_realtime" / "knowledge" / "lmta")),
                video_ids=video_ids or None,
                force_refresh=bool(getattr(args, "lmta_force_refresh", False)),
                log=log,
            )
            log.info(
                "[LMTA] Pipeline finalizado. videos=%s transcripts=%s rulebook=%s",
                result.get("videos_processed"),
                result.get("transcripts_used"),
                result.get("canonical_rulebook_path"),
            )
            return
        except Exception as e:
            log.critical(f"[LMTA] FallÃ³ la construcciÃ³n del conocimiento LMTA: {e}", exc_info=True)
            sys.exit(1)

    # ==============================
    # Parámetros de entrenamiento sano (CLI)
    # ==============================
    warmup_trades = int(getattr(args, "warmup", 128) or 128)
    release_every = int(getattr(args, "release_every", 500) or 500)
    replay_save_every = int(getattr(args, "replay_save_every", 5) or 5)
    replay_path = str(getattr(args, "replay_path", str(CHECKPOINTS_DIR / "replay_buffer.pkl")) or str(CHECKPOINTS_DIR / "replay_buffer.pkl"))
    replay_persist = not bool(getattr(args, "no_replay_persist", False))

    cfg: Dict[str, Any] = CONFIG or {}

    # Flags runtime: explicación
    try:
        cfg.setdefault("explain", {})
        if getattr(args, "explain", False):
            cfg["explain"]["enabled"] = True
        if getattr(args, "no_explain", False):
            cfg["explain"]["enabled"] = False
    except Exception:
        pass

    if not cfg:
        log.critical("[CONFIG] La configuración global (CONFIG) está vacía. Verifique core/settings.py.")
        sys.exit(1)
    log.info("[CONFIG] Configuración cargada automáticamente desde core.settings.")

    # Prechecks críticos (Tesseract/UI): fallar temprano, antes de iniciar el bot
    _apply_vision_runtime_policy(cfg)
    try:
        run_prechecks(cfg)
    except Exception:
        sys.exit(1)

    # 1) Definir Modo de Operación
    if "risk" not in cfg or not isinstance(cfg.get("risk"), dict):
        cfg["risk"] = {}
    TRAINING_MODE = bool(cfg["risk"].get("training_mode", True))

    # --train fuerza entrenamiento. En caso contrario, si se pide --real o se especifica cuenta (--demo/--live),
    # operamos en modo evaluación/inferencia (sin actualizar pesos por gradiente).
    if args.train:
        TRAINING_MODE = True
        cleanup_training(cfg)
    elif args.real or args.demo or args.live:
        TRAINING_MODE = False

    # Modo de cuenta (UI) deseado: 'demo' | 'real' | 'auto'
    desired_account = "auto"
    if args.demo:
        desired_account = "demo"
        # En DEMO no tiene sentido auto-forzar REAL al terminar entrenamiento.
        cfg["risk"]["auto_switch_to_real_after_training"] = False
    elif args.live:
        desired_account = "real"


    cfg["risk"]["training_mode"] = TRAINING_MODE
    if "trading" not in cfg or not isinstance(cfg.get("trading"), dict):
        cfg["trading"] = {}
    if getattr(args, "max_session_trades", None) is not None:
        try:
            session_limit = int(args.max_session_trades)
            if session_limit <= 0:
                raise ValueError("max_session_trades debe ser > 0")
            cfg["trading"]["max_session_trades"] = session_limit
            log.info(f"[SESSION_LIMIT] max_session_trades sobrescrito por CLI: {session_limit}")
        except Exception as e:
            log.critical(f"[SESSION_LIMIT] Valor inválido para --max-session-trades: {e}")
            sys.exit(1)

    log.info(f"[MODE] Modo final: {'TRAINING' if TRAINING_MODE else 'REAL'}")
    log.info(f"[ACCOUNT_MODE] UI deseada: {desired_account.upper()} (demo/real/auto)")

    # 2) Garantizar que el release refleje el último entrenamiento disponible.
    #    Esto cubre casos donde el último run TRAIN terminó abruptamente y dejó
    #    checkpoints/default.pth más nuevo que core/modelo_pesos_final.pth.
    _sync_release_from_default(DEFAULT_CKPT_PATH, WEIGHTS_PATH, log=log)

    # 3) Manejo de Pesos del Modelo (sano)
    # - TRAIN: reanuda desde checkpoints/default.pth si existe (continúa aprendiendo)
    # - REAL: usa core/modelo_pesos_final.pth (pesos congelados). Si no existe y hay default.pth, se copia una vez.
    weights: str | None = None

    if TRAINING_MODE:
        if DEFAULT_CKPT_PATH.exists():
            weights = str(DEFAULT_CKPT_PATH)
            log.info(f"[WEIGHTS] TRAIN → reanudando desde checkpoint: {DEFAULT_CKPT_PATH}")
        else:
            weights = None
            log.info("[WEIGHTS] TRAIN → sin checkpoint. Modelo inicia en random.")
    else:
        # Eval/operación pura: NUNCA entrenar ni guardar pesos al salir.
        if WEIGHTS_PATH.exists():
            weights = str(WEIGHTS_PATH)
            log.info(f"[WEIGHTS] REAL → cargando release: {WEIGHTS_PATH}")
        else:
            if DEFAULT_CKPT_PATH.exists():
                try:
                    import shutil as _shutil
                    WEIGHTS_PATH.parent.mkdir(parents=True, exist_ok=True)
                    _shutil.copy2(str(DEFAULT_CKPT_PATH), str(WEIGHTS_PATH))
                    weights = str(WEIGHTS_PATH)
                    log.warning(
                        f"[WEIGHTS] REAL → no existía {WEIGHTS_PATH}. "
                        f"Se copió desde {DEFAULT_CKPT_PATH} para evaluación pura."
                    )
                except Exception as e:
                    log.critical(f"[WEIGHTS] No se pudo crear release desde default.pth: {e}", exc_info=True)
                    sys.exit(1)
            else:
                log.critical(
                    f"[WEIGHTS] Modo REAL sin pesos. No existe {WEIGHTS_PATH} ni {DEFAULT_CKPT_PATH}. "
                    "Primero genera pesos con entrenamiento (--train) o copia un .pth válido."
                )
                sys.exit(1)

# 3) Calibración de Colores
    updated = auto_calibrate_colors_safe()
    if updated:
        log.info(f"[CALIBRATION] Colores calibrados: {list(updated.keys())}")

    # 4) Inicialización del sistema de visión
    dry_run = bool(cfg.get("dry_run", False))
    initialize_capture_system(config=cfg, dry_run=dry_run)
    # Calibración dinámica experimental: solo si calibration_mode=True
    if bool(cfg.get("calibration_mode", False)):
        initialize_dynamic_vision(config=cfg)
    else:
        log.info("[VISION] calibration_mode=False → se omite initialize_dynamic_vision (evita sobrescrituras).")
    log.info("[VISION] Sistema de Visión Inicializado.")

    # 5) Mouse
    mouse = MouseController(dry_run=dry_run)

    # 6) Acciones robustas + sincronizar con cfg para que core_engine use lo mismo
    actions_list = list(ACTIONS) if isinstance(ACTIONS, (list, tuple)) else []
    if len(actions_list) == 0:
        log.warning("[ACTIONS] ACTIONS vino vacío desde core.settings. Reconstruyendo acciones (fallback seguro).")
        actions_list = build_actions_fallback()
    log.info(f"[ACTIONS] Total acciones para el modelo: {len(actions_list)}")

    if "model" not in cfg or not isinstance(cfg.get("model"), dict):
        cfg["model"] = {}
    cfg["model"]["actions_list"] = actions_list  # ✅ clave: core_engine leerá esto también

    # 7) Configurar modelo
    mcfg = cfg.get("model", {}) if isinstance(cfg.get("model"), dict) else {}
    T_dim = int(MODEL_DIMS.get("SEQUENCE_LENGTH", 30))
    num_indicators = int(MODEL_DIMS.get("NUM_INDICATORS", 10))
    embedding_dim = int(MODEL_DIMS.get("EMBEDDING_DIM", 256))
    num_heads = int(MODEL_DIMS.get("NUM_HEADS", 8))
    num_layers = int(MODEL_DIMS.get("NUM_TRANSFORMER_LAYERS", 2))
    num_seq_features = int(mcfg.get("num_seq_features", MODEL_DIMS.get("NUM_SEQ_FEATURES", 5)))

    model = AdvancedTradingNet(
        actions_list=actions_list,
        embedding_dim=embedding_dim,
        num_heads=num_heads,
        num_transformer_layers=num_layers,
        T_dim=T_dim,
        num_indicators=num_indicators,
        num_seq_features=num_seq_features,
        freeze_transformer=bool(((cfg.get("training", {}) or {}).get("freeze_transformer_initially", None) if isinstance(cfg.get("training", {}), dict) else None)
                               if ((cfg.get("training", {}) or {}).get("freeze_transformer_initially", None) is not None)
                               else (mcfg.get("freeze_transformer_initially", True))),
    )

    # 8) Instancia del bot (pairs desde PAIRS_COORDS)
    pairs_list = list(PAIRS_COORDS.keys()) if isinstance(PAIRS_COORDS, dict) else []
    if not pairs_list:
        log.warning("[PAIRS] PAIRS_COORDS vino vacío o inválido. El bot no podrá rotar pares.")

    bot = AITradingBotPRO(
        model=model,
        pairs=pairs_list,
        mouse_controller=mouse,
        weights_path=weights,
        trading_cfg=cfg.get("trading", {}) if isinstance(cfg.get("trading"), dict) else {},
        config=cfg,
        training_mode=TRAINING_MODE,
        num_seq_features=num_seq_features,
        warmup_trades=warmup_trades,
        release_every=release_every,
        replay_save_every=replay_save_every,
        replay_persist=replay_persist,
        replay_path=replay_path,
        release_path=str(WEIGHTS_PATH),
        save_release_on_exit=bool(TRAINING_MODE),
        log=log,
        desired_account=desired_account,
    )

    # 9) Configuración de riesgo
    # (Los módulos de riesgo y entrenamiento se inicializan dentro de AITradingBotPRO)

    # 10) Inicio
    if hasattr(bot, "iniciar_sesión_segura"):
        log.info("[BOT] Intentando iniciar sesión segura...")
        bot.iniciar_sesión_segura()

    log.info("[BOT] Ejecutando loop principal…")
    bot.run_trading_loop()


if __name__ == "__main__":
    main()
