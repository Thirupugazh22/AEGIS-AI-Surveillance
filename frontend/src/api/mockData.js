export const MOCK_CAMERAS = [
  {
    id: "cam-01",
    name: "Camera 01 — Main Entrance Gate",
    location: "Building A - South Plaza",
    status: "online",
    fps: 30,
    resolution: "1080p",
    lastDetection: "Just now",
    alertCountToday: 3,
    detectionStatus: "WARNING",
    streamUrl: "https://images.unsplash.com/photo-1541888946425-d0fbb186a5b3?auto=format&fit=crop&w=800&q=80",
    hasWeapon: false,
  },
  {
    id: "cam-02",
    name: "Camera 02 — Perimeter Fence West",
    location: "West Boundary Wall",
    status: "online",
    fps: 25,
    resolution: "1080p",
    lastDetection: "4 mins ago",
    alertCountToday: 8,
    detectionStatus: "NORMAL",
    streamUrl: "https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=800&q=80",
    hasWeapon: false,
  },
  {
    id: "cam-03",
    name: "Camera 03 — Vehicle Checkpoint",
    location: "Gate 3 Security Booth",
    status: "online",
    fps: 30,
    resolution: "4K",
    lastDetection: "12 mins ago",
    alertCountToday: 14,
    detectionStatus: "NORMAL",
    streamUrl: "https://images.unsplash.com/photo-1557597774-9d273605dfa9?auto=format&fit=crop&w=800&q=80",
    hasWeapon: true,
  },
  {
    id: "cam-04",
    name: "Camera 04 — Central Lobby & Elevators",
    location: "Main Tower Level 1",
    status: "online",
    fps: 30,
    resolution: "1080p",
    lastDetection: "1 hr ago",
    alertCountToday: 1,
    detectionStatus: "NORMAL",
    streamUrl: "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=800&q=80",
    hasWeapon: false,
  },
  {
    id: "cam-05",
    name: "Camera 05 — Underground Parking B2",
    location: "Sub-level Parking Zone 4",
    status: "online",
    fps: 24,
    resolution: "720p IR",
    lastDetection: "2 hrs ago",
    alertCountToday: 5,
    detectionStatus: "WARNING",
    streamUrl: "https://images.unsplash.com/photo-1506521781263-d8422e82f27a?auto=format&fit=crop&w=800&q=80",
    hasWeapon: false,
  },
  {
    id: "cam-06",
    name: "Camera 06 — Rear Loading Dock",
    location: "Service Entrance",
    status: "offline",
    fps: 0,
    resolution: "1080p",
    lastDetection: "Signal Lost",
    alertCountToday: 0,
    detectionStatus: "OFFLINE",
    streamUrl: null,
    hasWeapon: false,
  }
];

export const MOCK_ALERTS = [
  {
    id: "ALT-9082",
    severity: "Critical",
    event: "Potential Weapon Detected",
    weapon: "Handgun",
    camera: "Camera 03 — Vehicle Checkpoint",
    confidence: 0.942,
    timestamp: "2026-08-11 19:38:12",
    status: "Pending",
    bbox: [142, 98, 310, 280],
    imagePreview: "https://images.unsplash.com/photo-1557597774-9d273605dfa9?auto=format&fit=crop&w=400&q=80",
    notes: "Automated alert triggered by YOLOv8 model. High confidence match."
  },
  {
    id: "ALT-9081",
    severity: "High",
    event: "Potential Weapon Detected",
    weapon: "Knife",
    camera: "Camera 02 — Perimeter Fence West",
    confidence: 0.887,
    timestamp: "2026-08-11 19:24:45",
    status: "Acknowledged",
    bbox: [210, 150, 280, 240],
    imagePreview: "https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=400&q=80",
    notes: "Security operator acknowledged. Officer dispatched to sector 2."
  },
  {
    id: "ALT-9079",
    severity: "Critical",
    event: "Potential Weapon Detected",
    weapon: "Automatic Rifle",
    camera: "Camera 03 — Vehicle Checkpoint",
    confidence: 0.961,
    timestamp: "2026-08-11 18:50:04",
    status: "Reviewed",
    bbox: [90, 80, 420, 360],
    imagePreview: "https://images.unsplash.com/photo-1541888946425-d0fbb186a5b3?auto=format&fit=crop&w=400&q=80",
    notes: "Confirmed by security team. Emergency protocols verified."
  },
  {
    id: "ALT-9075",
    severity: "Medium",
    event: "Suspicious Loitering Detected",
    weapon: "None",
    camera: "Camera 05 — Underground Parking B2",
    confidence: 0.764,
    timestamp: "2026-08-11 17:15:30",
    status: "Reviewed",
    bbox: [300, 120, 450, 400],
    imagePreview: "https://images.unsplash.com/photo-1506521781263-d8422e82f27a?auto=format&fit=crop&w=400&q=80",
    notes: "Person loitering in restricted parking area for > 8 minutes."
  },
  {
    id: "ALT-9070",
    severity: "Low",
    event: "Unattended Object Detected",
    weapon: "None",
    camera: "Camera 04 — Central Lobby & Elevators",
    confidence: 0.690,
    timestamp: "2026-08-11 16:40:19",
    status: "Resolved",
    bbox: [180, 220, 260, 310],
    imagePreview: "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=400&q=80",
    notes: "Baggage left near elevator lobby. Claimed by owner."
  }
];

export const MOCK_DETECTION_HISTORY = [
  {
    id: "REC-1049",
    timestamp: "2026-08-11 19:38:12",
    camera: "Camera 03 — Vehicle Checkpoint",
    detectionType: "Weapon Detection",
    weaponClass: "Handgun",
    confidence: 0.942,
    status: "Flagged",
    thumbnail: "https://images.unsplash.com/photo-1557597774-9d273605dfa9?auto=format&fit=crop&w=200&q=80"
  },
  {
    id: "REC-1048",
    timestamp: "2026-08-11 19:24:45",
    camera: "Camera 02 — Perimeter Fence West",
    detectionType: "Weapon Detection",
    weaponClass: "Knife",
    confidence: 0.887,
    status: "Reviewed",
    thumbnail: "https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=200&q=80"
  },
  {
    id: "REC-1047",
    timestamp: "2026-08-11 18:50:04",
    camera: "Camera 03 — Vehicle Checkpoint",
    detectionType: "Weapon Detection",
    weaponClass: "Automatic Rifle",
    confidence: 0.961,
    status: "Flagged",
    thumbnail: "https://images.unsplash.com/photo-1541888946425-d0fbb186a5b3?auto=format&fit=crop&w=200&q=80"
  },
  {
    id: "REC-1046",
    timestamp: "2026-08-11 17:15:30",
    camera: "Camera 05 — Underground Parking B2",
    detectionType: "Human Detection",
    weaponClass: "None (Person)",
    confidence: 0.910,
    status: "Cleared",
    thumbnail: "https://images.unsplash.com/photo-1506521781263-d8422e82f27a?auto=format&fit=crop&w=200&q=80"
  },
  {
    id: "REC-1045",
    timestamp: "2026-08-11 16:40:19",
    camera: "Camera 04 — Central Lobby & Elevators",
    detectionType: "Object Detection",
    weaponClass: "None (Bag)",
    confidence: 0.725,
    status: "Cleared",
    thumbnail: "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=200&q=80"
  },
  {
    id: "REC-1044",
    timestamp: "2026-08-11 15:02:11",
    camera: "Camera 01 — Main Entrance Gate",
    detectionType: "Weapon Detection",
    weaponClass: "Shotgun",
    confidence: 0.834,
    status: "Flagged",
    thumbnail: "https://images.unsplash.com/photo-1541888946425-d0fbb186a5b3?auto=format&fit=crop&w=200&q=80"
  }
];

export const MOCK_BEHAVIOR_TIMELINE = [
  { time: "19:35:10", text: "Person detected entering Zone 3", type: "info" },
  { time: "19:36:02", text: "Movement tracking initiated for Target #82", type: "info" },
  { time: "19:37:15", text: "Suspicious pacing / loitering detected near checkpoint", type: "warning" },
  { time: "19:38:12", text: "Potential weapon detected (Handgun - 94.2%)", type: "critical" },
  { time: "19:38:15", text: "Automated critical alert generated ALT-9082", type: "critical" }
];

export const MOCK_ANALYTICS_DATA = {
  weaponDistribution: [
    { class: "Handgun", count: 42, color: "#ef4444" },
    { class: "Knife", count: 28, color: "#f97316" },
    { class: "Automatic Rifle", count: 15, color: "#dc2626" },
    { class: "Shotgun", count: 12, color: "#eab308" },
    { class: "SMG", count: 9, color: "#3b82f6" },
    { class: "Sniper", count: 5, color: "#8b5cf6" },
    { class: "Grenade Launcher", count: 3, color: "#ec4899" },
    { class: "Bazooka", count: 1, color: "#6366f1" },
    { class: "Sword", count: 4, color: "#14b8a6" }
  ],
  hourlyTrend: [
    { time: "00:00", detections: 2, alerts: 0 },
    { time: "04:00", detections: 1, alerts: 0 },
    { time: "08:00", detections: 12, alerts: 2 },
    { time: "12:00", detections: 28, alerts: 5 },
    { time: "16:00", detections: 34, alerts: 8 },
    { time: "20:00", detections: 19, alerts: 3 }
  ],
  cameraWiseDetections: [
    { camera: "Cam 03 Checkpoint", count: 54 },
    { camera: "Cam 02 Perimeter", count: 32 },
    { camera: "Cam 05 Parking B2", count: 21 },
    { camera: "Cam 01 Main Gate", count: 14 },
    { camera: "Cam 04 Lobby", count: 8 }
  ],
  severityBreakdown: [
    { name: "Critical", value: 18, color: "#ef4444" },
    { name: "High", value: 27, color: "#f97316" },
    { name: "Medium", value: 45, color: "#eab308" },
    { name: "Low", value: 30, color: "#3b82f6" }
  ]
};
