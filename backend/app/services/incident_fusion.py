"""
AEGIS Surveillance - Two-Stage Incident Confirmation & Evidence Fusion Engine
==============================================================================
Combines Stage-1 fine-grained object & behaviour detections (YOLO Weapons, Roles,
ST-GCN Kinematics) with Stage-2 holistic R3D-18 video-level incident classification.

Suggested Outcomes:
  - CONFIRMED_BY_MULTIPLE_SIGNALS: First-stage incident evidence and second-stage
    classification provide mutually supporting evidence.
  - POSSIBLE_INCIDENT: Evidence is incomplete, ambiguous, or partially consistent.
  - NEEDS_REVIEW: Disagreement between stages, low confidence, or contradictory signals.
  - NO_INCIDENT_INDICATED: No incident evidence observed in the analyzed video.

Ethical & Scientific Rules:
  - A Violence prediction supports a violence-related candidate.
  - A Weaponized prediction supports a weapon-related candidate, but does not prove a weapon is present.
  - A Normal prediction must NOT automatically cancel verified Stage-1 weapon detection or strong evidence.
  - A weapon detection alone does not establish violent intent or criminal activity.
  - Role classification (e.g. Thief, Police) does not establish intent or crime.
  - Disagreements preserve both findings and flag for human review.
  - Model scores are NOT calibrated real-world probabilities.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional


class IncidentConfirmationStatus(str, Enum):
    CONFIRMED_BY_MULTIPLE_SIGNALS = "CONFIRMED_BY_MULTIPLE_SIGNALS"
    POSSIBLE_INCIDENT = "POSSIBLE_INCIDENT"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    NO_INCIDENT_INDICATED = "NO_INCIDENT_INDICATED"


@dataclass
class Stage1Summary:
    has_weapon: bool = False
    weapon_count: int = 0
    top_weapon: str = "None"
    top_weapon_conf: float = 0.0
    has_abnormal_behavior: bool = False
    top_behavior_subtype: str = "Normal / Walking"
    top_behavior_conf: float = 0.0
    alert_count: int = 0
    critical_or_high_alerts: int = 0


@dataclass
class Stage2Summary:
    dominant_class: str = "Normal"
    mean_normal_score: float = 0.0
    mean_violence_score: float = 0.0
    mean_weaponized_score: float = 0.0
    peak_violence_score: float = 0.0
    peak_weaponized_score: float = 0.0
    windows_count: int = 0
    windows: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class IncidentConfirmationResult:
    confirmation_status: IncidentConfirmationStatus
    status_label: str
    explanation: str
    reasons: List[str] = field(default_factory=list)
    stage1_evidence: Dict[str, Any] = field(default_factory=dict)
    stage2_evidence: Dict[str, Any] = field(default_factory=dict)
    timeline_events: List[Dict[str, Any]] = field(default_factory=list)


class IncidentConfirmationFusion:
    """
    Transparent, configurable evidence fusion engine combining Stage 1 & Stage 2.
    """

    def __init__(
        self,
        violence_threshold: float = 0.40,
        weaponized_threshold: float = 0.40,
        high_confidence_thresh: float = 0.70,
    ):
        self.violence_threshold = violence_threshold
        self.weaponized_threshold = weaponized_threshold
        self.high_confidence_thresh = high_confidence_thresh

    def fuse(
        self,
        stage1: Stage1Summary,
        stage2: Optional[Stage2Summary] = None,
    ) -> IncidentConfirmationResult:
        reasons: List[str] = []
        timeline_events: List[Dict[str, Any]] = []

        s1_dict = {
            "has_weapon": stage1.has_weapon,
            "weapon_count": stage1.weapon_count,
            "top_weapon": stage1.top_weapon,
            "top_weapon_conf": round(stage1.top_weapon_conf, 4),
            "has_abnormal_behavior": stage1.has_abnormal_behavior,
            "top_behavior_subtype": stage1.top_behavior_subtype,
            "top_behavior_conf": round(stage1.top_behavior_conf, 4),
            "alert_count": stage1.alert_count,
            "critical_or_high_alerts": stage1.critical_or_high_alerts,
        }

        if stage2 is None:
            # Stage 2 unavailable or disabled
            reasons.append("Second-stage R3D-18 video classifier was not invoked or unavailable.")
            status = (
                IncidentConfirmationStatus.POSSIBLE_INCIDENT
                if (stage1.has_weapon or stage1.has_abnormal_behavior)
                else IncidentConfirmationStatus.NO_INCIDENT_INDICATED
            )
            return IncidentConfirmationResult(
                confirmation_status=status,
                status_label=status.value.replace("_", " ").title(),
                explanation="Assessment based exclusively on Stage-1 detection pipeline.",
                reasons=reasons,
                stage1_evidence=s1_dict,
                stage2_evidence={"status": "Not Evaluated"},
                timeline_events=[],
            )

        s2_dict = {
            "dominant_class": stage2.dominant_class,
            "mean_scores": {
                "Normal": round(stage2.mean_normal_score, 4),
                "Violence": round(stage2.mean_violence_score, 4),
                "Weaponized": round(stage2.mean_weaponized_score, 4),
            },
            "peak_scores": {
                "Violence": round(stage2.peak_violence_score, 4),
                "Weaponized": round(stage2.peak_weaponized_score, 4),
            },
            "windows_count": stage2.windows_count,
        }

        # Build timeline change events from Stage 2 windows
        last_class = None
        for w in stage2.windows:
            c = w.get("predicted_class", "Normal")
            if c != last_class:
                timeline_events.append({
                    "start_time_sec": w.get("start_time_sec", 0.0),
                    "end_time_sec": w.get("end_time_sec", 0.0),
                    "timestamp": w.get("timestamp_str", ""),
                    "state": c,
                    "confidence": w.get("confidence", 0.0),
                })
                last_class = c

        s2_supports_violence = (
            stage2.dominant_class == "Violence" or
            stage2.peak_violence_score >= self.violence_threshold or
            stage2.mean_violence_score >= self.violence_threshold
        )
        s2_supports_weaponized = (
            stage2.dominant_class == "Weaponized" or
            stage2.peak_weaponized_score >= self.weaponized_threshold or
            stage2.mean_weaponized_score >= self.weaponized_threshold
        )
        s2_is_normal = (stage2.dominant_class == "Normal" and not s2_supports_violence and not s2_supports_weaponized)

        s1_has_threat = (stage1.has_weapon or stage1.has_abnormal_behavior or stage1.alert_count > 0)
        s1_violence = (
            stage1.has_abnormal_behavior and
            stage1.top_behavior_subtype in ["Aggressive Behaviour", "Falling", "Staggering"]
        )

        # Decision matrix
        if s1_has_threat:
            # Case 1: Stage 1 detected threat, Stage 2 also indicates incident (Violence or Weaponized)
            if s2_supports_violence or s2_supports_weaponized:
                if (stage1.has_weapon and s2_supports_weaponized) or (s1_violence and s2_supports_violence):
                    status = IncidentConfirmationStatus.CONFIRMED_BY_MULTIPLE_SIGNALS
                    reasons.append(
                        f"Mutually reinforcing evidence: Stage-1 detected {stage1.top_weapon if stage1.has_weapon else stage1.top_behavior_subtype} "
                        f"corroborated by Stage-2 R3D-18 video classification ({stage2.dominant_class}, peak={max(stage2.peak_violence_score, stage2.peak_weaponized_score):.2f})."
                    )
                    explanation = "Incident confirmed by multiple independent model signals across spatial object and temporal video domains."
                else:
                    status = IncidentConfirmationStatus.CONFIRMED_BY_MULTIPLE_SIGNALS
                    reasons.append(
                        f"Cross-modal anomaly corroboration: Stage-1 indicated {stage1.top_weapon if stage1.has_weapon else stage1.top_behavior_subtype} "
                        f"while Stage-2 registered elevated incident scores ({stage2.dominant_class})."
                    )
                    explanation = "Potential high-risk event corroborated by multi-stage anomaly indicators."

            # Case 2: Stage 1 detected threat, but Stage 2 predicted Normal (DISAGREEMENT)
            else:
                status = IncidentConfirmationStatus.NEEDS_REVIEW
                if stage1.has_weapon:
                    reasons.append(
                        f"Stage Disagreement: Stage-1 verified object detection for {stage1.top_weapon} ({stage1.top_weapon_conf*100:.0f}%), "
                        f"while Stage-2 holistic video classifier predicted Normal ({stage2.mean_normal_score*100:.0f}%). "
                        "Stage-2 Normal classification does NOT cancel verified weapon detection."
                    )
                else:
                    reasons.append(
                        f"Stage Disagreement: Stage-1 identified behavioral anomaly ({stage1.top_behavior_subtype}), "
                        f"but Stage-2 R3D-18 classified video as Normal ({stage2.mean_normal_score*100:.0f}%)."
                    )
                reasons.append("Flagged for human operator review to verify visual context.")
                explanation = "Model disagreement between fine-grained detection and holistic video classification. Requires manual operator inspection."

        else:
            # Case 3: Stage 1 detected no threat, but Stage 2 predicted Violence or Weaponized
            if s2_supports_violence or s2_supports_weaponized:
                status = IncidentConfirmationStatus.POSSIBLE_INCIDENT
                reasons.append(
                    f"Stage-2 R3D-18 indicated video-level {stage2.dominant_class} activity "
                    f"(Violence={stage2.peak_violence_score:.2f}, Weaponized={stage2.peak_weaponized_score:.2f}), "
                    "despite absence of explicit Stage-1 weapon bounding boxes."
                )
                reasons.append("Weaponized prediction reflects temporal visual cues, but does not prove a physical weapon was present.")
                explanation = "Holistic video classification suggests potential incident activity that was not captured by object bounding boxes."

            # Case 4: Neither stage detected threat
            else:
                status = IncidentConfirmationStatus.NO_INCIDENT_INDICATED
                reasons.append("No weapon detected, no abnormal kinematics observed, and Stage-2 R3D-18 classified activity as Normal.")
                reasons.append("Notice: 'NO_INCIDENT_INDICATED' represents absence of detected cues, not certified proof of real-world safety.")
                explanation = "Both pipeline stages concur that video demonstrates normal baseline activity."

        return IncidentConfirmationResult(
            confirmation_status=status,
            status_label=status.value.replace("_", " ").title(),
            explanation=explanation,
            reasons=reasons,
            stage1_evidence=s1_dict,
            stage2_evidence=s2_dict,
            timeline_events=timeline_events,
        )


# Global singleton instance
incident_confirmation_fusion = IncidentConfirmationFusion()
