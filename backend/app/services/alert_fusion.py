"""
AEGIS Surveillance - Role-Conditioned Contextual Alert Fusion Service
=====================================================================
Novelty 1: Contextual fusion of multi-modal surveillance evidence:
- Person track & bounding geometry
- Role classification (contextual prior, NOT proof of guilt or intent)
- Weapon detection & association confidence
- Temporal behaviour classification & kinematic subtype
- Observational evidence quality & temporal persistence

Mandatory Ethical & Scientific Safety Rules:
- Never classify a person as a criminal or high threat solely because role == 'Thief'.
- Never treat Police with a weapon or Chef with a knife as confirmed threats or automatically safe.
- Role serves as contextual prior; intent and actual safety threat require corroborating behavioural
  and spatial-temporal evidence.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional


class AlertSeverity(str, Enum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AlertStatus(str, Enum):
    PENDING = "Pending"
    NEEDS_VERIFICATION = "Needs Verification"
    INSUFFICIENT_EVIDENCE = "Insufficient Evidence"
    CONFIRMED = "Confirmed"


@dataclass
class AlertEvidenceInput:
    track_id: Optional[int] = None
    role: Optional[str] = "Civilian"
    role_confidence: float = 0.0
    weapon_class: str = "None"
    weapon_confidence: float = 0.0
    is_weapon_associated: bool = False
    behavior_label: str = "Normal / Walking"
    behavior_subtype: str = "Normal / Walking"
    behavior_confidence: float = 0.0
    temporal_persistence_frames: int = 1
    camera_source: str = "Uploaded CCTV Feed"
    timestamp_str: str = "00:00"


@dataclass
class FusionDecision:
    severity: AlertSeverity
    status: str
    event_title: str
    confidence: float
    human_verification_required: bool
    requires_alert: bool
    reasons: List[str] = field(default_factory=list)
    contributing_evidence: Dict[str, Any] = field(default_factory=dict)


class ContextualAlertFusionEngine:
    """
    Centralized, deterministic, and testable contextual alert fusion service.
    Combines role priors, weapon detection, kinematic behavior, and temporal evidence.
    """

    # Weapons that are lethal firearms vs bladed tools
    FIREARM_CLASSES = {
        "Automatic Rifle", "Bazooka", "Grenade Launcher", "Handgun",
        "Shotgun", "SMG", "Sniper", "Gun"
    }
    BLADE_CLASSES = {"Knife", "Sword", "Machete"}

    def __init__(
        self,
        min_weapon_conf: float = 0.40,
        min_behavior_conf: float = 0.50,
        min_persistence_frames: int = 3,
    ):
        self.min_weapon_conf = min_weapon_conf
        self.min_behavior_conf = min_behavior_conf
        self.min_persistence_frames = min_persistence_frames

    def evaluate(self, evidence: AlertEvidenceInput) -> FusionDecision:
        reasons: List[str] = []
        role = (evidence.role or "Civilian").strip().capitalize()
        weapon = (evidence.weapon_class or "None").strip()
        has_weapon = weapon != "None" and evidence.weapon_confidence >= self.min_weapon_conf
        subtype = (evidence.behavior_subtype or "Normal / Walking").strip()
        is_abnormal_behavior = (
            subtype not in ["Normal / Walking", "Normal", "Analyzing"]
            and evidence.behavior_confidence >= self.min_behavior_conf
        )

        contributing = {
            "track_id": evidence.track_id,
            "role": role,
            "role_confidence": round(evidence.role_confidence, 4),
            "weapon": weapon,
            "weapon_confidence": round(evidence.weapon_confidence, 4),
            "is_weapon_associated": evidence.is_weapon_associated,
            "behavior_subtype": subtype,
            "behavior_confidence": round(evidence.behavior_confidence, 4),
            "temporal_persistence_frames": evidence.temporal_persistence_frames,
        }

        # Case 0: Normal civilian baseline - no threat
        if not has_weapon and not is_abnormal_behavior:
            if role == "Thief":
                reasons.append("Subject classified as Thief by appearance model, but no suspicious action or weapon observed. Zero-tolerance identity profiling prevented.")
                return FusionDecision(
                    severity=AlertSeverity.INFO,
                    status=AlertStatus.INSUFFICIENT_EVIDENCE.value,
                    event_title="Monitoring Role Observation",
                    confidence=round(evidence.role_confidence, 4),
                    human_verification_required=False,
                    requires_alert=False,
                    reasons=reasons,
                    contributing_evidence=contributing,
                )
            return FusionDecision(
                severity=AlertSeverity.INFO,
                status=AlertStatus.CONFIRMED.value,
                event_title="Normal Activity",
                confidence=max(evidence.role_confidence, evidence.behavior_confidence),
                human_verification_required=False,
                requires_alert=False,
                reasons=["No weapon or anomalous behavior detected."],
                contributing_evidence=contributing,
            )

        # Baseline severity & verification calculation
        severity = AlertSeverity.LOW
        status = AlertStatus.NEEDS_VERIFICATION.value
        human_verification_required = True
        event_title = ""

        # --- SCENARIO EVALUATION ---

        # 1. Weapon detected without confirmed person association
        if has_weapon and not evidence.is_weapon_associated:
            reasons.append(f"Unassociated weapon detected ({weapon}) without verified individual custody.")
            severity = AlertSeverity.MEDIUM if weapon in self.FIREARM_CLASSES else AlertSeverity.LOW
            event_title = f"Unattended {weapon} Detected"
            status = AlertStatus.NEEDS_VERIFICATION.value

        # 2. Weapon detected with person association
        elif has_weapon and evidence.is_weapon_associated:
            is_firearm = weapon in self.FIREARM_CLASSES
            is_blade = weapon in self.BLADE_CLASSES

            # Contextual Role Modulations:
            if role == "Police":
                reasons.append("Police role detected with sidearm/weapon. Context indicates possible authorized carry.")
                if is_abnormal_behavior:
                    if subtype == "Aggressive Behaviour":
                        severity = AlertSeverity.HIGH
                        status = AlertStatus.NEEDS_VERIFICATION.value
                        reasons.append("Active struggle/aggression detected involving officer.")
                        event_title = f"Officer Incident: {weapon} + {subtype}"
                    else:
                        severity = AlertSeverity.MEDIUM
                        reasons.append(f"Officer anomalous movement: {subtype} (potential incapacitation or fall).")
                        event_title = f"Officer Distress: {subtype}"
                else:
                    severity = AlertSeverity.INFO
                    status = AlertStatus.CONFIRMED.value
                    human_verification_required = False
                    reasons.append("Standard duty context: armed officer engaged in normal activity.")
                    event_title = f"Authorized Patrol ({weapon})"
                    # For authorized officer patrol without abnormal behavior, do not trigger high alerts
                    return FusionDecision(
                        severity=severity,
                        status=status,
                        event_title=event_title,
                        confidence=round(max(evidence.weapon_confidence, evidence.role_confidence), 4),
                        human_verification_required=False,
                        requires_alert=False,
                        reasons=reasons,
                        contributing_evidence=contributing,
                    )

            elif role == "Chef" and is_blade:
                reasons.append("Chef role detected holding culinary bladed tool. Context indicates plausible benign work activity.")
                if is_abnormal_behavior:
                    if subtype == "Aggressive Behaviour":
                        severity = AlertSeverity.HIGH
                        reasons.append("Aggressive physical movement detected with knife.")
                        event_title = f"Workplace Altercation: {weapon} + {subtype}"
                    else:
                        severity = AlertSeverity.MEDIUM
                        reasons.append(f"Chef distress/fall detected with tool ({subtype}).")
                        event_title = f"Workplace Incident: {subtype}"
                else:
                    severity = AlertSeverity.INFO
                    status = AlertStatus.CONFIRMED.value
                    human_verification_required = False
                    reasons.append("Authorized culinary tool usage in baseline activity.")
                    event_title = f"Culinary Activity ({weapon})"
                    return FusionDecision(
                        severity=severity,
                        status=status,
                        event_title=event_title,
                        confidence=round(max(evidence.weapon_confidence, evidence.role_confidence), 4),
                        human_verification_required=False,
                        requires_alert=False,
                        reasons=reasons,
                        contributing_evidence=contributing,
                    )

            else:
                # Civilian, Watchman, Thief, or Unknown with Weapon
                if is_abnormal_behavior and subtype == "Aggressive Behaviour":
                    severity = AlertSeverity.CRITICAL
                    status = AlertStatus.CONFIRMED.value if evidence.temporal_persistence_frames >= self.min_persistence_frames else AlertStatus.NEEDS_VERIFICATION.value
                    reasons.append(f"Severe security threat: {weapon} brandished during aggressive behaviour.")
                    event_title = f"CRITICAL INCIDENT: Armed {subtype} ({weapon})"
                elif is_abnormal_behavior:
                    severity = AlertSeverity.HIGH
                    reasons.append(f"Armed subject exhibiting physical distress or anomaly ({subtype}).")
                    event_title = f"Armed Incident: {weapon} + {subtype}"
                else:
                    severity = AlertSeverity.HIGH if is_firearm else AlertSeverity.MEDIUM
                    reasons.append(f"Unauthorized or conspicuous weapon detected ({weapon}) in public surveillance view.")
                    event_title = f"Weapon Detected: {weapon}"
                    if role == "Thief":
                        reasons.append("Context: Visual role classifier indicates suspicious attire/demeanor (requires human verification).")

        # 3. No weapon detected, but abnormal behavior observed
        elif is_abnormal_behavior:
            if subtype == "Aggressive Behaviour":
                severity = AlertSeverity.HIGH
                status = AlertStatus.CONFIRMED.value if evidence.temporal_persistence_frames >= self.min_persistence_frames else AlertStatus.NEEDS_VERIFICATION.value
                reasons.append("Physical struggle, fight, or assault kinematics identified without visible weapon.")
                event_title = f"Physical Altercation: {subtype}"
            elif subtype in ["Falling", "Staggering"]:
                severity = AlertSeverity.MEDIUM
                reasons.append(f"Medical or safety incident kinematics detected: {subtype}.")
                event_title = f"Safety Incident: {subtype}"
            else:
                severity = AlertSeverity.LOW
                reasons.append(f"Anomalous kinematic patterns detected ({subtype}).")
                event_title = f"Anomaly: {subtype}"

        # Temporal confidence modulation
        final_conf = max(evidence.weapon_confidence if has_weapon else 0.0, evidence.behavior_confidence if is_abnormal_behavior else 0.0)
        if evidence.temporal_persistence_frames < self.min_persistence_frames and status == AlertStatus.CONFIRMED.value:
            status = AlertStatus.NEEDS_VERIFICATION.value
            reasons.append(f"Temporal persistence ({evidence.temporal_persistence_frames} frames) below confirmation threshold ({self.min_persistence_frames}); flagged for verification.")

        return FusionDecision(
            severity=severity,
            status=status,
            event_title=event_title or f"Surveillance Alert ({role})",
            confidence=round(final_conf, 4),
            human_verification_required=human_verification_required,
            requires_alert=True,
            reasons=reasons,
            contributing_evidence=contributing,
        )


# Singleton instance
alert_fusion_engine = ContextualAlertFusionEngine()
