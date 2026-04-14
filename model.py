import cv2
import numpy as np
import math

GRID_SIZE = 58
GRID_GAP = 12
MIN_MARK_DISTANCE = 80
MAX_MARKS = 18


def detect_horizon(img):
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    sky_mask = cv2.inRange(hsv, np.array([85, 20, 60]), np.array([140, 255, 255]))
    sky_ratios = np.mean(sky_mask > 0, axis=1)

    candidate_rows = []
    for y in range(int(h * 0.05), int(h * 0.55)):
        if sky_ratios[y] > 0.45:
            candidate_rows.append(y)

    if candidate_rows:
        horizon_sky = max(candidate_rows)
        below = min(h - 1, horizon_sky + 20)
        if sky_ratios[below] < sky_ratios[horizon_sky] * 0.75:
            return horizon_sky

    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    edges = cv2.Canny(blur, 50, 150)

    lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi / 180,
        threshold=85,
        minLineLength=w // 3,
        maxLineGap=50
    )

    if lines is None:
        return 0

    candidates = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        dx = x2 - x1
        dy = y2 - y1

        if dx == 0:
            continue

        angle = abs(math.degrees(math.atan2(dy, dx)))
        length = math.sqrt(dx * dx + dy * dy)
        avg_y = (y1 + y2) // 2

        if angle < 8 and h * 0.08 < avg_y < h * 0.55:
            candidates.append((length, avg_y))

    if not candidates:
        return 0

    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def green_ratio(hsv_zone):
    lower_green = np.array([35, 35, 35])
    upper_green = np.array([90, 255, 255])
    mask = cv2.inRange(hsv_zone, lower_green, upper_green)
    return np.mean(mask > 0)


def water_ratio(hsv_zone):
    lower_blue = np.array([85, 30, 40])
    upper_blue = np.array([140, 255, 255])
    mask = cv2.inRange(hsv_zone, lower_blue, upper_blue)
    return np.mean(mask > 0)


def sky_ratio(hsv_zone):
    lower_sky = np.array([85, 20, 60])
    upper_sky = np.array([140, 255, 255])
    mask = cv2.inRange(hsv_zone, lower_sky, upper_sky)
    return np.mean(mask > 0)


def dryness_score(hsv_zone, gray_zone):
    brightness = float(np.mean(gray_zone))

    lower_dry = np.array([8, 15, 90])
    upper_dry = np.array([35, 190, 255])
    dry_mask = cv2.inRange(hsv_zone, lower_dry, upper_dry)
    dry_ratio = float(np.mean(dry_mask > 0))

    score = 0.7 * dry_ratio + 0.3 * min(brightness / 255.0, 1.0)

    if score >= 0.52:
        status = "жоғары құрғақтық"
    elif score >= 0.34:
        status = "орташа құрғақтық"
    else:
        status = "төмен құрғақтық"

    return status, score, dry_ratio, brightness


def openness_score(gray_zone):
    contrast = float(np.std(gray_zone))
    score = max(0.0, min(1.0, 1.0 - contrast / 60.0))

    if score >= 0.68:
        status = "жоғары ашықтық"
    elif score >= 0.45:
        status = "орташа ашықтық"
    else:
        status = "төмен ашықтық"

    return status, score, contrast


def air_status(gray_zone, hsv_zone):
    contrast = float(np.std(gray_zone))
    saturation = float(np.mean(hsv_zone[:, :, 1]))
    brightness = float(np.mean(gray_zone))

    if contrast < 20 and saturation < 75 and brightness > 125:
        return "ауаның ластану қаупі жоғары"
    elif contrast < 32 and saturation < 100:
        return "ауаның ластану қаупі орташа"
    return "ауаның жағдайы қолайлы"


def zone_score(hsv_zone, gray_zone):
    g = green_ratio(hsv_zone)
    w = water_ratio(hsv_zone)
    s = sky_ratio(hsv_zone)

    _, dry_score, dry_ratio, brightness = dryness_score(hsv_zone, gray_zone)
    _, open_score, contrast = openness_score(gray_zone)

    score = 0.0
    score += dry_score * 0.45
    score += open_score * 0.35
    score += max(0.0, 1.0 - g * 4.0) * 0.30

    if g > 0.12:
        score -= 0.45
    if w > 0.08:
        score -= 0.75
    if s > 0.20:
        score -= 1.20
    if contrast > 38:
        score -= 0.25
    if brightness < 80:
        score -= 0.15

    return {
        "score": score,
        "green": g,
        "water": w,
        "sky": s,
        "dry_ratio": dry_ratio,
        "brightness": brightness,
        "contrast": contrast,
        "dry_score": dry_score,
        "open_score": open_score,
    }


def far_enough(cx, cy, selected, min_dist):
    for px, py in selected:
        if math.hypot(cx - px, cy - py) < min_dist:
            return False
    return True


def final_text(mark_count, avg_score):
    if mark_count >= 10 and avg_score >= 0.62:
        return "қауіп деңгейі жоғары"
    elif mark_count >= 4 and avg_score >= 0.42:
        return "қауіп деңгейі орташа"
    return "жағдай қолайлы"


def analyze_image(image_path):
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError("Сурет табылмады немесе ашылмады.")

    result = img.copy()
    h, w = img.shape[:2]

    horizon_y = detect_horizon(img)
    horizon_found = horizon_y > 0

    if horizon_found:
        cv2.line(result, (0, horizon_y), (w, horizon_y), (255, 255, 0), 2)

    work_img = img[horizon_y:h, :] if horizon_found else img.copy()
    hsv_all = cv2.cvtColor(work_img, cv2.COLOR_BGR2HSV)
    gray_all = cv2.cvtColor(work_img, cv2.COLOR_BGR2GRAY)

    air = air_status(gray_all, hsv_all)
    dryness_text, _, _, _ = dryness_score(hsv_all, gray_all)
    openness_text, _, _ = openness_score(gray_all)

    step = GRID_SIZE + GRID_GAP
    candidates = []
    start_y = horizon_y if horizon_found else 0

    for y in range(start_y, h - GRID_SIZE + 1, step):
        for x in range(0, w - GRID_SIZE + 1, step):
            zone = img[y:y + GRID_SIZE, x:x + GRID_SIZE]
            hsv_zone = cv2.cvtColor(zone, cv2.COLOR_BGR2HSV)
            gray_zone = cv2.cvtColor(zone, cv2.COLOR_BGR2GRAY)

            info = zone_score(hsv_zone, gray_zone)

            good_zone = (
                info["green"] < 0.09 and
                info["water"] < 0.05 and
                info["sky"] < 0.10 and
                info["dry_score"] >= 0.34 and
                info["open_score"] >= 0.42 and
                info["brightness"] >= 95
            )

            if good_zone:
                cx = x + GRID_SIZE // 2
                cy = y + GRID_SIZE // 2
                candidates.append((info["score"], x, y, cx, cy))

    candidates.sort(key=lambda item: item[0], reverse=True)

    selected_centers = []
    selected = []

    for score, x, y, cx, cy in candidates:
        if score < 0.38:
            continue
        if not far_enough(cx, cy, selected_centers, MIN_MARK_DISTANCE):
            continue

        selected.append((score, x, y, cx, cy))
        selected_centers.append((cx, cy))

        if len(selected) >= MAX_MARKS:
            break

    for score, x, y, cx, cy in selected:
        cv2.rectangle(result, (x, y), (x + GRID_SIZE, y + GRID_SIZE), (0, 0, 255), 2)
        cv2.circle(result, (cx, cy), 4, (0, 0, 255), -1)

    mark_count = len(selected)
    avg_score = sum(item[0] for item in selected) / mark_count if mark_count else 0.0
    final_result = final_text(mark_count, avg_score)

    result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)

    return {
        "image_rgb": result_rgb,
        "horizon": "көкжиек анықталды" if horizon_found else "көкжиек анықталмады",
        "air": air,
        "dryness": dryness_text,
        "openness": openness_text,
        "marks": mark_count,
        "final": final_result
    }