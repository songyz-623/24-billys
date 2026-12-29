"""Localized labels for human output. Protocol values and user content stay unchanged."""

from __future__ import annotations

import re
import i18n

KEYS = """brief task style background preferences scope avoid methods skills handoff origin subject summary files decisions risks next previous criteria check review private shared exit""".split()
LABELS = {
    "en": "Brief|Task|Style|Background|Preferences|Scope|Do not|Methods|Skills|Handoff|from|Subject|Summary|Deliverables|Decisions|Risks|Next|Previous|Criteria|Verification required|Approval required|Private notes|Shared decisions|Report evidence or blockers. Respect private notes.",
    "zh-CN": "聚光灯简报|当前任务|表达风格|背景|性格与工作品味|核心职责|严禁越界|已掌握方法|专属技能|上一棒交接单|来自|主题|摘要|交付物|关键决定|风险与未完成|下一步建议|前作|验收条件|必须完成验证|需明确批准|我的私有记忆与经验|项目共享共识与决策|退场契约 · 按证据收尾，未完成请报告阻塞，不读取他人私有记忆。",
    "zh-TW": "聚光燈簡報|目前任務|表達風格|背景|工作偏好|核心職責|禁止事項|已掌握方法|專屬技能|交接單|來自|主題|摘要|交付項目|重要決定|風險|下一步|前作|驗收條件|必須完成驗證|需明確核准|私人筆記|專案共識|請回報驗證結果或阻礙，尊重私人筆記。",
    "ja": "作業メモ|タスク|文体|背景|好み|担当範囲|禁止事項|手法|スキル|引き継ぎ|担当者|件名|概要|成果物|決定事項|リスク|次の作業|前回|完了条件|検証が必要|承認が必要|個人メモ|共有の決定事項|検証結果か障害を報告し、他人の個人メモは参照しないでください。",
    "ko": "작업 요약|작업|스타일|배경|선호|담당 범위|금지 사항|방법|기술|인계|보낸 사람|주제|요약|결과물|결정|위험|다음 단계|이전 작업|완료 조건|검증 필요|승인 필요|개인 메모|공유 결정|검증 결과나 장애를 보고하고 다른 사람의 개인 메모를 열지 마세요.",
    "es": "Informe|Tarea|Estilo|Contexto|Preferencias|Responsabilidades|Evitar|Métodos|Habilidades|Traspaso|de|Asunto|Resumen|Entregables|Decisiones|Riesgos|Siguiente paso|Anterior|Criterios|Verificación obligatoria|Aprobación obligatoria|Notas privadas|Decisiones compartidas|Comunica las pruebas o los impedimentos. Respeta las notas privadas.",
    "tr": "Özet|Görev|Üslup|Geçmiş|Tercihler|Kapsam|Yasaklar|Yöntemler|Beceriler|Devir|Gönderen|Konu|Özet|Çıktılar|Kararlar|Riskler|Sonraki adım|Önceki|Ölçütler|Doğrulama gerekli|Onay gerekli|Özel notlar|Ortak kararlar|Kanıtları veya engelleri bildir. Özel notlara saygı göster.",
    "ru": "Задание|Задача|Стиль|Контекст|Предпочтения|Обязанности|Запреты|Методы|Навыки|Передача|от|Тема|Итог|Результаты|Решения|Риски|Далее|Ранее|Критерии|Нужна проверка|Нужно одобрение|Личные заметки|Общие решения|Укажите результаты проверки или препятствия. Соблюдайте конфиденциальность.",
    "vi": "Tóm tắt|Nhiệm vụ|Phong cách|Bối cảnh|Sở thích|Phạm vi|Điều cấm|Phương pháp|Kỹ năng|Bàn giao|từ|Chủ đề|Tóm tắt|Sản phẩm|Quyết định|Rủi ro|Bước tiếp theo|Trước đó|Tiêu chí|Cần kiểm tra|Cần phê duyệt|Ghi chú riêng|Quyết định chung|Báo cáo bằng chứng hoặc trở ngại. Tôn trọng ghi chú riêng.",
}
CLI_KEYS = "scan stack team history tasks roles asleep memories inbox drafts route stopped search runtime project".split()
CLI = {
    "en": "Project Scan Report|Stack|Proposed team|Sessions|Tasks|Active roles|Dormant|Memories|Handoffs|Drafts|Routing|Stopped|Search|Runtime|Project",
    "zh-CN": "项目扫描报告|技术栈|建议团队|会话|任务|活跃角色|休眠|记忆|待办交接|草稿|路由建议|已撤灯|检索|运行时|项目",
    "zh-TW": "專案掃描報告|技術棧|建議團隊|工作階段|任務|啟用角色|休眠|記憶|待辦交接|草稿|分工建議|已停止|搜尋|執行環境|專案",
    "ja": "プロジェクト調査|技術構成|チーム案|セッション|タスク|担当者|休止中|記憶|引き継ぎ|下書き|担当の提案|停止済み|検索|実行環境|プロジェクト",
    "ko": "프로젝트 분석|기술 스택|추천 팀|세션|작업|활성 역할|휴면|기억|인계 목록|초안|담당 추천|중지됨|검색|실행 환경|프로젝트",
    "es": "Análisis del proyecto|Tecnologías|Equipo sugerido|Sesiones|Tareas|Roles activos|Inactivos|Recuerdos|Traspasos|Borradores|Asignación|Detenido|Búsqueda|Entorno|Proyecto",
    "tr": "Proje taraması|Teknolojiler|Önerilen ekip|Oturumlar|Görevler|Etkin roller|Pasif|Anılar|Devirler|Taslaklar|Atama|Durduruldu|Arama|Çalışma ortamı|Proje",
    "ru": "Анализ проекта|Технологии|Предложенная команда|Сеансы|Задачи|Активные роли|Неактивные|Память|Передачи|Черновики|Назначение|Остановлено|Поиск|Среда|Проект",
    "vi": "Quét dự án|Công nghệ|Nhóm đề xuất|Phiên|Nhiệm vụ|Vai trò hoạt động|Tạm nghỉ|Ký ức|Bàn giao|Bản nháp|Phân công|Đã dừng|Tìm kiếm|Môi trường|Dự án",
}


def labels(configured=None, hint=""):
    lang = i18n.resolve_lang(configured)
    if configured in (None, "auto") and lang == "en" and re.search(r"[一-鿿]", hint):
        lang = "zh-CN"
    result = dict(zip(KEYS, LABELS[lang].split("|")))
    result.update(zip(CLI_KEYS, CLI[lang].split("|")))
    result["sep"] = "：" if lang.startswith("zh") else " · "
    return result
