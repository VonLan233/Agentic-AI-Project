import { createContext, useContext, useState, useCallback, useEffect } from 'react'

const translations = {
  en: {
    // App
    'app.title': 'Requirements Analyst',
    'app.subtitle': 'Paste your requirements text, upload a document, or describe what you need. I\'ll analyze, structure, and generate a quality report.',
    'app.newAnalysis': 'New Analysis',
    'app.footer': 'ReqAgent v0.1 · Powered by LangGraph + Ollama',
    'app.you': 'You',
    'app.reqAgent': 'ReqAgent',
    'app.analysisFailed': 'Analysis failed:',
    'app.placeholderFile': 'Add notes about this document (optional)...',
    'app.placeholderText': 'Paste requirements text or describe what you need...',
    'app.inputHint': 'Supports Chinese / English / Malay · Drag & drop PDF/DOCX/PPTX · Mic recording · Shift+Enter for new line',
    'app.voiceRecording': 'Voice Recording',
    'app.unsupportedFormat': 'Unsupported file format. Supported:',

    // ResultsView
    'results.analysisComplete': 'Analysis Complete',
    'results.requirements': 'requirements',
    'results.issues': 'issues',
    'results.score': 'Score:',
    'results.tabSummary': 'Summary',
    'results.tabRequirements': 'Requirements',
    'results.tabIssues': 'Issues',
    'results.tabQuestions': 'Questions',
    'results.tabTranscript': 'Transcript',
    'results.tabDocument': 'SRS Document',
    'results.tabThinking': 'Thinking',
    'results.editMode': 'Edit Mode',
    'results.viewMode': 'View Mode',
    'results.export': 'Export',
    'results.translating': 'Translating...',
    'results.noDocument': 'No document generated',
    'results.noTranscript': 'No transcript available',
    'results.noIssues': 'No issues found',
    'results.noQuestions': 'No supplementary questions generated',
    'results.noCritical': 'No critical issues or conflicts found.',
    'results.addresses': 'Addresses:',
    'results.resolved': 'Resolved',
    'results.markResolved': 'Mark as resolved',

    // Score labels
    'score.excellent': 'Excellent',
    'score.good': 'Good',
    'score.needsImprovement': 'Needs Improvement',
    'score.poor': 'Poor',
    'score.descExcellent': 'Requirements are well-structured with minimal issues.',
    'score.descGood': 'Requirements are generally good with some areas for improvement.',
    'score.descNeedsImprovement': 'Several issues found that should be addressed before development.',
    'score.descPoor': 'Significant quality concerns — thorough review recommended.',

    // Summary
    'summary.overview': 'Requirements Overview',
    'summary.total': 'Total',
    'summary.functional': 'Functional',
    'summary.nonFunctional': 'Non-functional',
    'summary.topIssues': 'Top Issues',
    'summary.conflicts': 'Conflicts Detected',
    'summary.moreIssues': 'more issues — view Issues tab',

    // Issue severities
    'severity.error': 'Error',
    'severity.warning': 'Warn',
    'severity.info': 'Info',

    // Acceptance criteria
    'req.acceptanceCriteria': 'Acceptance Criteria',

    // RequirementEditor
    'editor.addRequirement': 'Add Requirement',
    'editor.newRequirement': 'New Requirement',
    'editor.undo': 'Undo',
    'editor.redo': 'Redo',

    // ExportDialog
    'export.title': 'Export Document',
    'export.format': 'Format',
    'export.reportType': 'Report Type',
    'export.language': 'Language',
    'export.cancel': 'Cancel',
    'export.download': 'Download',
    'export.exporting': 'Exporting...',
    'export.failed': 'Export failed:',
    'export.markdown': 'Markdown (.md)',
    'export.word': 'Word (.docx)',
    'export.pdf': 'PDF (.pdf)',
    'export.fullReport': 'Full Report',
    'export.reqOnly': 'Requirements Only',
    'export.langEn': 'English',
    'export.langZh': '中文',
    'export.langMs': 'Bahasa Melayu',
    'export.langAuto': 'Same as Input',

    // ProgressSteps
    'step.input_router': 'Input Processing',
    'step.language_detect': 'Language Detection',
    'step.req_splitter': 'Splitting Requirements',
    'step.req_structurer': 'Structuring',
    'step.req_classifier': 'Classifying',
    'step.quality_checks': 'Quality Analysis',
    'step.quality_merge': 'Merging Results',
    'step.question_generate': 'Generating Questions',
    'step.doc_generate': 'Generating Document',
    'step.translate_output': 'Translating',

    // Node labels (thinking tab)
    'node.language_detect': 'Language Detection',
    'node.req_splitter': 'Requirements Splitting',
    'node.req_structurer': 'Requirements Structuring',
    'node.req_classifier': 'Requirements Classification',
    'node.ambiguity_check': 'Ambiguity Analysis',
    'node.conflict_check': 'Conflict Detection',
    'node.completeness_check': 'Completeness Analysis',
    'node.doc_generate': 'Document Generation',
    'node.translate_output': 'Output Translation',
  },

  zh: {
    'app.title': '需求分析师',
    'app.subtitle': '粘贴需求文本、上传文档或描述您的需求。我将分析、结构化并生成质量报告。',
    'app.newAnalysis': '新建分析',
    'app.footer': 'ReqAgent v0.1 · 基于 LangGraph + Ollama',
    'app.you': '你',
    'app.reqAgent': 'ReqAgent',
    'app.analysisFailed': '分析失败：',
    'app.placeholderFile': '添加关于此文档的备注（可选）...',
    'app.placeholderText': '粘贴需求文本或描述您的需求...',
    'app.inputHint': '支持中文 / 英文 / 马来文 · 拖放 PDF/DOCX/PPTX · 麦克风录音 · Shift+Enter 换行',
    'app.voiceRecording': '语音录制',
    'app.unsupportedFormat': '不支持的文件格式。支持：',

    'results.analysisComplete': '分析完成',
    'results.requirements': '条需求',
    'results.issues': '个问题',
    'results.score': '分数：',
    'results.tabSummary': '概览',
    'results.tabRequirements': '需求',
    'results.tabIssues': '问题',
    'results.tabQuestions': '补充问题',
    'results.tabTranscript': '原文',
    'results.tabDocument': 'SRS 文档',
    'results.tabThinking': '思考过程',
    'results.editMode': '编辑模式',
    'results.viewMode': '查看模式',
    'results.export': '导出',
    'results.translating': '正在翻译...',
    'results.noDocument': '未生成文档',
    'results.noTranscript': '无原文可用',
    'results.noIssues': '未发现问题',
    'results.noQuestions': '未生成补充问题',
    'results.noCritical': '未发现严重问题或冲突。',
    'results.addresses': '针对：',
    'results.resolved': '已解决',
    'results.markResolved': '标记为已解决',

    'score.excellent': '优秀',
    'score.good': '良好',
    'score.needsImprovement': '需要改进',
    'score.poor': '较差',
    'score.descExcellent': '需求结构良好，问题极少。',
    'score.descGood': '需求总体良好，部分领域有改进空间。',
    'score.descNeedsImprovement': '发现多个问题，建议在开发前解决。',
    'score.descPoor': '存在重大质量问题 — 建议进行全面审查。',

    'summary.overview': '需求概览',
    'summary.total': '总计',
    'summary.functional': '功能性',
    'summary.nonFunctional': '非功能性',
    'summary.topIssues': '主要问题',
    'summary.conflicts': '检测到冲突',
    'summary.moreIssues': '更多问题 — 查看问题标签',

    'severity.error': '错误',
    'severity.warning': '警告',
    'severity.info': '信息',

    'req.acceptanceCriteria': '验收标准',

    'editor.addRequirement': '添加需求',
    'editor.newRequirement': '新建需求',
    'editor.undo': '撤销',
    'editor.redo': '重做',

    'export.title': '导出文档',
    'export.format': '格式',
    'export.reportType': '报告类型',
    'export.language': '语言',
    'export.cancel': '取消',
    'export.download': '下载',
    'export.exporting': '导出中...',
    'export.failed': '导出失败：',
    'export.markdown': 'Markdown (.md)',
    'export.word': 'Word (.docx)',
    'export.pdf': 'PDF (.pdf)',
    'export.fullReport': '完整报告',
    'export.reqOnly': '仅需求',
    'export.langEn': 'English',
    'export.langZh': '中文',
    'export.langMs': 'Bahasa Melayu',
    'export.langAuto': '与输入相同',

    'step.input_router': '输入处理',
    'step.language_detect': '语言检测',
    'step.req_splitter': '需求拆分',
    'step.req_structurer': '结构化',
    'step.req_classifier': '需求分类',
    'step.quality_checks': '质量分析',
    'step.quality_merge': '汇总结果',
    'step.question_generate': '生成问题',
    'step.doc_generate': '生成文档',
    'step.translate_output': '翻译输出',

    'node.language_detect': '语言检测',
    'node.req_splitter': '需求拆分',
    'node.req_structurer': '需求结构化',
    'node.req_classifier': '需求分类',
    'node.ambiguity_check': '模糊性分析',
    'node.conflict_check': '冲突检测',
    'node.completeness_check': '完整性分析',
    'node.doc_generate': '文档生成',
    'node.translate_output': '翻译输出',
  },

  ms: {
    'app.title': 'Penganalisis Keperluan',
    'app.subtitle': 'Tampal teks keperluan, muat naik dokumen, atau huraikan keperluan anda. Saya akan menganalisis, menyusun, dan menjana laporan kualiti.',
    'app.newAnalysis': 'Analisis Baharu',
    'app.footer': 'ReqAgent v0.1 · Dikuasakan oleh LangGraph + Ollama',
    'app.you': 'Anda',
    'app.reqAgent': 'ReqAgent',
    'app.analysisFailed': 'Analisis gagal:',
    'app.placeholderFile': 'Tambah nota tentang dokumen ini (pilihan)...',
    'app.placeholderText': 'Tampal teks keperluan atau huraikan keperluan anda...',
    'app.inputHint': 'Menyokong Cina / Inggeris / Melayu · Seret & lepas PDF/DOCX/PPTX · Rakaman mikrofon · Shift+Enter baris baharu',
    'app.voiceRecording': 'Rakaman Suara',
    'app.unsupportedFormat': 'Format fail tidak disokong. Disokong:',

    'results.analysisComplete': 'Analisis Selesai',
    'results.requirements': 'keperluan',
    'results.issues': 'isu',
    'results.score': 'Skor:',
    'results.tabSummary': 'Ringkasan',
    'results.tabRequirements': 'Keperluan',
    'results.tabIssues': 'Isu',
    'results.tabQuestions': 'Soalan',
    'results.tabTranscript': 'Transkrip',
    'results.tabDocument': 'Dokumen SRS',
    'results.tabThinking': 'Pemikiran',
    'results.editMode': 'Mod Edit',
    'results.viewMode': 'Mod Lihat',
    'results.export': 'Eksport',
    'results.translating': 'Sedang menterjemah...',
    'results.noDocument': 'Tiada dokumen dijana',
    'results.noTranscript': 'Tiada transkrip tersedia',
    'results.noIssues': 'Tiada isu ditemui',
    'results.noQuestions': 'Tiada soalan tambahan dijana',
    'results.noCritical': 'Tiada isu kritikal atau konflik ditemui.',
    'results.addresses': 'Menangani:',
    'results.resolved': 'Selesai',
    'results.markResolved': 'Tanda sebagai selesai',

    'score.excellent': 'Cemerlang',
    'score.good': 'Baik',
    'score.needsImprovement': 'Perlu Penambahbaikan',
    'score.poor': 'Lemah',
    'score.descExcellent': 'Keperluan tersusun dengan baik dan isu minimum.',
    'score.descGood': 'Keperluan secara amnya baik dengan beberapa ruang untuk penambahbaikan.',
    'score.descNeedsImprovement': 'Beberapa isu ditemui yang perlu ditangani sebelum pembangunan.',
    'score.descPoor': 'Kebimbangan kualiti yang ketara — semakan menyeluruh disyorkan.',

    'summary.overview': 'Gambaran Keseluruhan Keperluan',
    'summary.total': 'Jumlah',
    'summary.functional': 'Fungsional',
    'summary.nonFunctional': 'Bukan fungsional',
    'summary.topIssues': 'Isu Utama',
    'summary.conflicts': 'Konflik Dikesan',
    'summary.moreIssues': 'lagi isu — lihat tab Isu',

    'severity.error': 'Ralat',
    'severity.warning': 'Amaran',
    'severity.info': 'Info',

    'req.acceptanceCriteria': 'Kriteria Penerimaan',

    'editor.addRequirement': 'Tambah Keperluan',
    'editor.newRequirement': 'Keperluan Baharu',
    'editor.undo': 'Buat asal',
    'editor.redo': 'Buat semula',

    'export.title': 'Eksport Dokumen',
    'export.format': 'Format',
    'export.reportType': 'Jenis Laporan',
    'export.language': 'Bahasa',
    'export.cancel': 'Batal',
    'export.download': 'Muat turun',
    'export.exporting': 'Mengeksport...',
    'export.failed': 'Eksport gagal:',
    'export.markdown': 'Markdown (.md)',
    'export.word': 'Word (.docx)',
    'export.pdf': 'PDF (.pdf)',
    'export.fullReport': 'Laporan Penuh',
    'export.reqOnly': 'Keperluan Sahaja',
    'export.langEn': 'English',
    'export.langZh': '中文',
    'export.langMs': 'Bahasa Melayu',
    'export.langAuto': 'Sama seperti Input',

    'step.input_router': 'Pemprosesan Input',
    'step.language_detect': 'Pengesanan Bahasa',
    'step.req_splitter': 'Pemisahan Keperluan',
    'step.req_structurer': 'Penstrukturan',
    'step.req_classifier': 'Pengelasan',
    'step.quality_checks': 'Analisis Kualiti',
    'step.quality_merge': 'Penggabungan Keputusan',
    'step.question_generate': 'Menjana Soalan',
    'step.doc_generate': 'Menjana Dokumen',
    'step.translate_output': 'Penterjemahan',

    'node.language_detect': 'Pengesanan Bahasa',
    'node.req_splitter': 'Pemisahan Keperluan',
    'node.req_structurer': 'Penstrukturan Keperluan',
    'node.req_classifier': 'Pengelasan Keperluan',
    'node.ambiguity_check': 'Analisis Kekaburan',
    'node.conflict_check': 'Pengesanan Konflik',
    'node.completeness_check': 'Analisis Kelengkapan',
    'node.doc_generate': 'Penjanaan Dokumen',
    'node.translate_output': 'Penterjemahan Output',
  },
}

const LanguageContext = createContext()

export function LanguageProvider({ children }) {
  const [language, setLanguage] = useState(() => {
    return localStorage.getItem('reqagent-language') || 'en'
  })

  useEffect(() => {
    localStorage.setItem('reqagent-language', language)
  }, [language])

  const t = useCallback((key) => {
    return translations[language]?.[key] || translations.en[key] || key
  }, [language])

  return (
    <LanguageContext.Provider value={{ language, setLanguage, t }}>
      {children}
    </LanguageContext.Provider>
  )
}

export function useTranslation() {
  const ctx = useContext(LanguageContext)
  if (!ctx) throw new Error('useTranslation must be used within LanguageProvider')
  return ctx
}

export const SUPPORTED_LANGUAGES = [
  { code: 'en', label: 'EN' },
  { code: 'zh', label: '中' },
  { code: 'ms', label: 'MS' },
]
