<template>
  <div class="vuln-analysis-page">
    <!-- 规则上传与管理 -->
    <el-card class="rules-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>漏洞分析管理</span>
          <div class="actions">
            <el-upload
              :show-file-list="false"
              :auto-upload="false"
              accept=".json"
              :on-change="handleRuleFile"
            >
              <el-button type="primary">
                <el-icon><Upload /></el-icon>
                上传规则
              </el-button>
            </el-upload>
            <el-button type="danger" @click="clearRules" :disabled="rules.length === 0">
              清空规则
            </el-button>
          </div>
        </div>
      </template>

      <el-table :data="rules" style="width: 100%" max-height="260">
        <el-table-column prop="id" label="规则ID" width="160" />
        <el-table-column prop="name" label="规则名称" min-width="220" />
        <el-table-column prop="severity" label="等级" width="120">
          <template #default="{ row }">
            <el-tag :type="severityType(row.severity)">{{ row.severity }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="模式" min-width="240">
          <template #default="{ row }">
            <el-text type="info" size="small">
              headers: {{ (row.patterns?.headers || []).length }}，
              body_contains: {{ (row.patterns?.body_contains || []).length }}，
              status_codes: {{ (row.patterns?.status_codes || []).join('/') || '-' }}
            </el-text>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 目标分析 -->
    <el-card class="analyze-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>目标分析</span>
          <div class="actions">
            <el-input v-model="target" placeholder="请输入目标，如 http://example.com" style="max-width: 360px" />
            <el-button type="primary" :disabled="!target" @click="runAnalyze" :loading="analyzing">
              开始分析
            </el-button>
          </div>
        </div>
      </template>

      <div v-if="lastError" class="error-box">
        <el-alert :title="lastError" type="error" show-icon />
      </div>

      <el-table :data="results" style="width: 100%">
        <el-table-column prop="rule_id" label="规则ID" width="160" />
        <el-table-column prop="name" label="规则名称" min-width="220" />
        <el-table-column prop="severity" label="等级" width="120">
          <template #default="{ row }">
            <el-tag :type="severityType(row.severity)">{{ row.severity }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="命中原因" min-width="260" />
        <el-table-column label="操作" width="100" align="center">
          <template #default>
            <el-button v-if="targetUrl" type="primary" link @click="openUrl(targetUrl)">访问</el-button>
            <el-text v-else type="info" size="small">不可访问</el-text>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="暂无分析结果" />
        </template>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Upload } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getAnalysisRules, uploadAnalysisRules, clearAnalysisRules, analyzeTargetByRules } from '@/services/collector'

const rules = ref([])
const target = ref('')
const targetUrl = ref('')
const results = ref([])
const analyzing = ref(false)
const lastError = ref('')

const severityType = (s) => {
  if (s === '高危') return 'danger'
  if (s === '中危') return 'warning'
  if (s === '低危') return 'info'
  return ''
}

const refreshRules = async () => {
  try {
    const res = await getAnalysisRules()
    rules.value = res.data?.rules || []
  } catch (e) {
  }
}

const handleRuleFile = async (file) => {
  try {
    const raw = await file.raw.text()
    const json = JSON.parse(raw)
    await uploadAnalysisRules(json)
    ElMessage.success('规则上传成功')
    refreshRules()
  } catch (e) {
    ElMessage.error('规则文件解析失败')
  }
}

const clearRules = async () => {
  await clearAnalysisRules()
  rules.value = []
}

const openUrl = (url) => {
  window.open(url, '_blank', 'noopener,noreferrer')
}

const runAnalyze = async () => {
  if (!target.value) return
  analyzing.value = true
  lastError.value = ''
  results.value = []
  try {
    const res = await analyzeTargetByRules(target.value)
    targetUrl.value = res.data?.target || ''
    results.value = res.data?.matches || []
  } catch (e) {
    lastError.value = e.message || '分析失败'
  } finally {
    analyzing.value = false
  }
}

onMounted(() => {
  refreshRules()
})
</script>

<style scoped>
.vuln-analysis-page {
  padding: 0;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.card-header .actions {
  display: flex;
  gap: 8px;
  align-items: center;
}
.rules-card {
  margin-bottom: 16px;
}
.error-box { margin-bottom: 12px; }
</style>
