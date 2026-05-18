<template>
  <div class="api-discovery">
    <el-card class="input-card">
      <template #header>
        <div class="card-header">
          <span>API 安全探查</span>
          <el-button text bg size="small" @click="showHistory = true">
            历史记录
          </el-button>
        </div>
      </template>

      <!-- 主要扫描表单 -->
      <el-form
        :inline="true"
        :model="scanForm"
        class="scan-form"
        @submit.prevent
      >
        <el-form-item label="目标地址" class="flex-grow">
          <el-input
            v-model="scanForm.target"
            placeholder="example.com/api"
            clearable
            class="target-input"
          >
            <template #prepend>
              <el-select
                v-model="scanProtocol"
                style="width: 90px"
                placeholder="协议"
              >
                <el-option label="HTTP" value="http://" />
                <el-option label="HTTPS" value="https://" />
              </el-select>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item>
          <el-button @click="toggleConfig">
            {{ showConfig ? "收起配置" : "高级配置" }}
            <el-icon class="el-icon--right"
              ><component :is="showConfig ? 'ArrowUp' : 'ArrowDown'"
            /></el-icon>
          </el-button>
        </el-form-item>

        <el-form-item>
          <el-button-group>
            <el-button type="primary" @click="startScan" :loading="loading">
              {{ loading ? "正在分析..." : "开始探查" }}
            </el-button>
            <el-button
              v-if="
                selectedTask &&
                ['running', 'pending'].includes(selectedTask.status)
              "
              @click="cancelScan"
              type="danger"
              plain
            >
              取消
            </el-button>
          </el-button-group>
        </el-form-item>
      </el-form>

      <!-- 高级配置区域 -->
      <el-collapse-transition>
        <div v-show="showConfig" class="config-panel">
          <el-tabs v-model="authTab" class="config-tabs" type="border-card">
            <el-tab-pane label="无认证" name="none">
              <p class="hint-text">仅扫描公开接口，无需配置令牌。</p>
            </el-tab-pane>
            <el-tab-pane label="单令牌" name="token">
              <el-form-item label="访问令牌 (Bearer Token)" class="full-width">
                <el-input
                  v-model="scanForm.userToken"
                  type="textarea"
                  :rows="2"
                  placeholder="eyJ..."
                />
              </el-form-item>
            </el-tab-pane>
            <el-tab-pane label="权限提升检测" name="privilege">
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="低权限令牌" class="full-width">
                    <el-input
                      v-model="scanForm.userToken"
                      type="textarea"
                      :rows="2"
                    />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="高权限令牌" class="full-width">
                    <el-input
                      v-model="scanForm.adminToken"
                      type="textarea"
                      :rows="2"
                    />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-tab-pane>
            <el-tab-pane label="越权检测 (IDOR)" name="idor">
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="攻击者令牌 (User A)" class="full-width">
                    <el-input
                      v-model="scanForm.userToken"
                      type="textarea"
                      :rows="2"
                    />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="受害者令牌 (User B)" class="full-width">
                    <el-input
                      v-model="scanForm.testUserToken"
                      type="textarea"
                      :rows="2"
                    />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-tab-pane>
            <el-tab-pane label="自定义接口" name="custom">
              <el-form-item label="补充接口列表 (每行一个)" class="full-width">
                <el-input
                  v-model="scanForm.customEndpoints"
                  type="textarea"
                  :rows="4"
                  placeholder="/api/v1/users&#10;/api/v1/admin"
                />
              </el-form-item>
            </el-tab-pane>
          </el-tabs>
        </div>
      </el-collapse-transition>

      <!-- 进度条区域 -->
      <div
        v-if="
          selectedTask && ['running', 'pending'].includes(selectedTask.status)
        "
        class="progress-section"
      >
        <div class="status-info">
          <el-text type="primary" size="large">{{
            selectedTask.message || "正在扫描..."
          }}</el-text>
        </div>
        <el-progress
          :percentage="selectedTask.progress"
          :status="selectedTask.status === 'running' ? '' : 'success'"
          :stroke-width="8"
          class="progress-bar"
        >
          <template #default="{ percentage }">
            <span class="percentage-text">{{ percentage }}%</span>
          </template>
        </el-progress>

        <div class="progress-details">
          <el-text size="small" type="info">
            <span class="detail-label">已发现接口:</span>
            <span class="detail-value">{{
              selectedTask.result?.endpoints?.length || 0
            }}</span>
          </el-text>
          <el-text
            size="small"
            type="danger"
            v-if="(selectedTask.result?.vulnerabilities?.length || 0) > 0"
          >
            <span class="detail-label">发现漏洞:</span>
            <span class="detail-value">{{
              selectedTask.result?.vulnerabilities?.length || 0
            }}</span>
          </el-text>
        </div>
      </div>
    </el-card>

    <!-- 结果区域 -->
    <div class="result-container" v-if="selectedTask">
      <!-- 结果头部：任务信息与统计 -->
      <div class="result-summary">
        <div class="summary-header">
          <div class="task-info">
            <span class="task-target">{{ selectedTask.target }}</span>
            <el-tag
              :type="statusType(selectedTask.status)"
              size="small"
              class="ml-2"
            >
              {{ displayStatus(selectedTask.status) }}
            </el-tag>
          </div>
          <div class="task-actions">
            <el-button
              v-if="selectedTask.status === 'completed'"
              size="small"
              @click="exportReport"
            >
              导出报告
            </el-button>
          </div>
        </div>

        <!-- 统计行 -->
        <div
          class="stats-row"
          v-if="
            selectedTask.status !== 'pending' &&
            selectedTask.status !== 'running'
          "
        >
          <div class="stat-box">
            <div class="stat-value">
              {{
                selectedTask.result?.stats?.total_endpoints ??
                selectedTask.result?.endpoints?.length ??
                0
              }}
            </div>
            <div class="stat-label">发现接口</div>
          </div>
          <div class="stat-box">
            <div class="stat-value text-danger">
              {{ selectedTask.result?.stats?.vuln_count ?? 0 }}
            </div>
            <div class="stat-label">漏洞数量</div>
          </div>
          <div class="stat-box">
            <div class="stat-value text-warning">
              {{ selectedTask.result?.vulnerabilities?.length ?? 0 }}
            </div>
            <div class="stat-label">风险项</div>
          </div>
        </div>
      </div>

      <!-- 左右分栏内容 -->
      <div class="split-layout">
        <!-- 左侧：接口列表 -->
        <div class="left-panel">
          <el-card
            class="panel-card"
            :body-style="{
              padding: '0',
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
            }"
          >
            <template #header>
              <div class="panel-header">
                <span>发现接口</span>
                <el-tag size="small" type="info" effect="plain" round>
                  {{ selectedTask.result?.endpoints?.length || 0 }}
                </el-tag>
              </div>
            </template>
            <el-table
              :data="
                (selectedTask.result?.endpoints || []).map((e) => ({ path: e }))
              "
              stripe
              style="width: 100%"
              height="100%"
              class="result-table"
            >
              <el-table-column prop="path" label="路径" show-overflow-tooltip />
              <template #empty>
                <div class="empty-state">暂无接口数据</div>
              </template>
            </el-table>
          </el-card>
        </div>

        <!-- 右侧：风险与认证 -->
        <div class="right-panel">
          <el-card
            class="panel-card"
            :body-style="{
              padding: '0',
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
            }"
          >
            <el-tabs v-model="activeResultTab" class="panel-tabs">
              <el-tab-pane label="漏洞列表" name="vulns">
                <el-table
                  :data="selectedTask.result?.vulnerabilities || []"
                  stripe
                  style="width: 100%"
                  height="100%"
                  class="result-table"
                >
                  <el-table-column prop="severity" label="等级" width="80">
                    <template #default="scope">
                      <el-tag
                        :type="severityType(scope.row.severity)"
                        size="small"
                        >{{ displaySeverity(scope.row.severity) }}</el-tag
                      >
                    </template>
                  </el-table-column>
                  <el-table-column
                    prop="type"
                    label="类型"
                    width="140"
                    show-overflow-tooltip
                  />
                  <el-table-column
                    prop="endpoint"
                    label="接口"
                    min-width="180"
                    show-overflow-tooltip
                  />
                  <el-table-column
                    prop="description"
                    label="描述"
                    min-width="200"
                    show-overflow-tooltip
                  />
                  <template #empty>
                    <div class="empty-state">暂无漏洞数据</div>
                  </template>
                </el-table>
              </el-tab-pane>

              <el-tab-pane label="认证校验" name="auth">
                <el-table
                  :data="authValidationRows"
                  stripe
                  style="width: 100%"
                  height="100%"
                  class="result-table"
                >
                  <el-table-column prop="role" label="角色" width="120" />
                  <el-table-column prop="status" label="状态" width="100">
                    <template #default="scope">
                      <el-tag
                        :type="scope.row.valid ? 'success' : 'danger'"
                        size="small"
                      >
                        {{ displayAuthStatus(scope.row) }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column
                    prop="endpoint_used"
                    label="测试接口"
                    width="180"
                    show-overflow-tooltip
                  />
                  <el-table-column
                    prop="last_status_code"
                    label="响应码"
                    width="80"
                  />
                  <el-table-column
                    prop="details"
                    label="详情"
                    show-overflow-tooltip
                  />
                  <template #empty>
                    <div class="empty-state">无认证校验数据</div>
                  </template>
                </el-table>
              </el-tab-pane>
            </el-tabs>
          </el-card>
        </div>
      </div>
    </div>

    <div v-else class="empty-placeholder">
      <el-empty description="请配置并开始新的扫描任务" />
    </div>

    <!-- 历史记录抽屉 -->
    <el-drawer v-model="showHistory" title="扫描历史" size="400px">
      <el-table
        :data="recentTasks"
        style="width: 100%"
        @row-click="selectTask"
        highlight-current-row
        class="history-table"
      >
        <el-table-column prop="target" label="目标" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="scope">
            <el-tag :type="statusType(scope.row.status)" size="small">
              {{ displayStatus(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="时间" width="100">
          <template #default="scope">
            <span class="text-xs text-gray-400">
              {{ formatTime(scope.row.startTime) }}
            </span>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, onUnmounted, computed } from "vue";
import { ElMessage } from "element-plus";
import { ArrowDown, ArrowUp } from "@element-plus/icons-vue";
import {
  startApiScan,
  getApiScanStatus,
  cancelApiScan,
} from "@/services/collector";

const loading = ref(false);
const showHistory = ref(false);
const showConfig = ref(false); // 控制高级配置显隐
const activeResultTab = ref("vulns");
const scanProtocol = ref("http://");

const scanForm = reactive({
  target: "",
  userToken: "",
  adminToken: "",
  testUserToken: "",
  customEndpoints: "",
});
const authTab = ref("none");
const recentTasks = ref([]);
const selectedTask = ref(null);
let pollTimer = null;

const toggleConfig = () => {
  showConfig.value = !showConfig.value;
};

const authValidationRows = computed(() => {
  const validation = selectedTask.value?.result?.auth_validation || {};
  return Object.entries(validation).map(([role, info]) => ({
    role,
    ...(info || {}),
  }));
});

const statusType = (status) => {
  const map = {
    completed: "success",
    failed: "danger",
    running: "primary",
    pending: "info",
  };
  return map[status] || "info";
};

const severityType = (severity) => {
  const map = {
    critical: "danger",
    high: "danger",
    medium: "warning",
    low: "info",
  };
  return map[severity] || "info";
};

const displayStatus = (status) => {
  const map = {
    pending: "等待中",
    running: "进行中",
    completed: "已完成",
    failed: "失败",
    cancelled: "已取消",
  };
  return map[status] || status || "-";
};

const displaySeverity = (severity) => {
  const map = {
    critical: "严重",
    high: "高危",
    medium: "中危",
    low: "低危",
  };
  return map[severity] || severity || "-";
};

const displayAuthStatus = (row) => {
  const raw = row?.status || (row?.valid ? "valid" : "invalid");
  const map = {
    valid: "有效",
    invalid: "无效",
    expired: "已过期",
    missing: "缺失",
  };
  return map[raw] || raw || "-";
};

const formatTime = (iso) => {
  if (!iso) return "-";
  const d = new Date(iso);
  return `${d.getHours()}:${d.getMinutes()}`;
};

const startScan = async () => {
  if (!scanForm.target) {
    ElMessage.warning("请输入目标地址");
    return;
  }
  let target = scanForm.target;
  if (!/^https?:\/\//i.test(target)) {
    target = scanProtocol.value + target;
  }

  const authConfig = {};

  if (authTab.value === "token") {
    if (scanForm.userToken) authConfig.user_token = scanForm.userToken;
  } else if (authTab.value === "privilege") {
    if (scanForm.userToken) authConfig.user_token = scanForm.userToken;
    if (scanForm.adminToken) authConfig.admin_token = scanForm.adminToken;
  } else if (authTab.value === "idor") {
    if (scanForm.userToken) authConfig.user_token = scanForm.userToken;
    if (scanForm.testUserToken)
      authConfig.test_user_token = scanForm.testUserToken;
  }

  const endpoints = parseCustomEndpoints(scanForm.customEndpoints || "");
  loading.value = true;
  try {
    const data = await startApiScan(target, authConfig, { endpoints });
    ElMessage.success("扫描已启动");
    const taskId = data.data.taskId;
    const newTask = {
      id: taskId,
      target: target,
      status: "pending",
      progress: 0,
      startTime: new Date().toISOString(),
    };
    recentTasks.value.unshift(newTask);
    selectedTask.value = newTask;
    startPolling(taskId);
  } catch (e) {
    ElMessage.error("启动扫描失败");
  } finally {
    loading.value = false;
  }
};

const selectTask = (task) => {
  selectedTask.value = task;
  showHistory.value = false;
  if (task.status === "running" || task.status === "pending") {
    startPolling(task.id);
  }
};

const exportReport = () => {
  if (!selectedTask.value || !selectedTask.value.result) return;

  const report = {
    task_id: selectedTask.value.id,
    target: selectedTask.value.target,
    scan_time: new Date().toISOString(),
    stats: selectedTask.value.result.stats,
    vulnerabilities: selectedTask.value.result.vulnerabilities,
    endpoints: selectedTask.value.result.endpoints,
    auth_validation: selectedTask.value.result.auth_validation,
  };

  const blob = new Blob([JSON.stringify(report, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `api_scan_report_${selectedTask.value.target.replace(
    /[^a-z0-9]/gi,
    "_"
  )}.json`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
};

const startPolling = (taskId) => {
  if (pollTimer) clearInterval(pollTimer);

  pollTimer = setInterval(async () => {
    try {
      const data = await getApiScanStatus(taskId);
      const taskData = data.data;
      const idx = recentTasks.value.findIndex((t) => t.id === taskId);
      if (idx !== -1) {
        recentTasks.value[idx] = { ...recentTasks.value[idx], ...taskData };
      }

      if (selectedTask.value && selectedTask.value.id === taskId) {
        selectedTask.value = { ...selectedTask.value, ...taskData };
      }

      if (
        taskData.status === "completed" ||
        taskData.status === "failed" ||
        taskData.status === "cancelled"
      ) {
        clearInterval(pollTimer);
      }
    } catch (e) {
      clearInterval(pollTimer);
    }
  }, 2000);
};

const cancelScan = async () => {
  if (!selectedTask.value?.id) return;
  try {
    await cancelApiScan(selectedTask.value.id);
    selectedTask.value = {
      ...selectedTask.value,
      status: "cancelled",
      message: "已取消扫描",
    };
    ElMessage.success("已发送取消请求");
  } catch (e) {
    ElMessage.error("取消扫描失败");
  }
};

const parseCustomEndpoints = (raw) => {
  const lines = String(raw || "")
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.length > 0);

  const normalized = lines.map((line) => {
    if (/^https?:\/\//i.test(line)) {
      try {
        const parsed = new URL(line);
        const path = parsed.pathname || "/";
        const search = parsed.search || "";
        return `${path}${search}`;
      } catch (e) {
        return line;
      }
    }
    return line.startsWith("/") ? line : `/${line}`;
  });

  return Array.from(new Set(normalized));
};

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer);
});
</script>

<style scoped>
.api-discovery {
  padding: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-color);
}

.input-card {
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid var(--card-border);
  flex-shrink: 0;
  margin-bottom: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
  font-size: 14px;
  color: var(--text-primary);
}

/* 扫描表单样式 - 内联紧凑 */
.scan-form {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}

.scan-form :deep(.el-form-item) {
  margin-bottom: 0;
  margin-right: 12px;
}

.scan-form :deep(.el-form-item.flex-grow) {
  flex: 1;
  display: flex;
}

.scan-form :deep(.el-form-item__content) {
  flex: 1;
}

.target-input {
  width: 100%;
}

/* 高级配置面板 */
.config-panel {
  margin-top: 16px;
  border-top: 1px solid var(--border-color-lighter);
  padding-top: 16px;
  background-color: var(--bg-color-overlay);
}

.config-tabs {
  border: none;
  box-shadow: none;
}

.full-width {
  width: 100%;
}

.hint-text {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 12px;
}
.progress-section {
  margin-top: 20px;
  padding: 20px 28px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  flex-shrink: 0;
  position: relative;
  overflow: hidden;
}

.progress-section::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  width: 4px;
  height: 100%;
  background: linear-gradient(180deg, #4facfe 0%, #00f2fe 100%);
  box-shadow: 0 0 10px rgba(79, 172, 254, 0.5);
}

.status-info {
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.progress-details {
  margin-top: 12px;
  display: flex;
  gap: 16px;
  font-size: 13px;
}

.detail-label {
  font-weight: 500;
  color: #64748b;
  margin-right: 4px;
}

.detail-value {
  font-weight: 700;
  color: #1e293b;
  font-size: 14px;
}

/* 结果区域样式 - 左右分栏布局 */
.result-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 16px;
  background-color: var(--bg-color-page, #f5f7fa);
}

.result-summary {
  background: var(--bg-color);
  border-radius: 4px;
  border: 1px solid var(--border-color-lighter);
  margin-bottom: 16px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  flex-shrink: 0;
}

.summary-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-color-lighter);
}

.task-info {
  display: flex;
  align-items: center;
}

.task-target {
  font-weight: 600;
  font-size: 15px;
  color: var(--text-primary);
  margin-right: 8px;
}
.stats-row {
  display: flex;
  background: var(--bg-color-overlay, #fafafa);
}

.stat-box {
  flex: 1;
  text-align: center;
  padding: 12px;
  border-right: 1px solid var(--border-color-lighter);
}

.stat-box:last-child {
  border-right: none;
}

.stat-value {
  font-size: 18px;
  font-weight: 700;
  line-height: 1.2;
  margin-bottom: 2px;
  color: var(--text-primary);
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.text-danger {
  color: var(--el-color-danger);
}

.text-warning {
  color: var(--el-color-warning);
}

/* 左右分栏 */
.split-layout {
  flex: 1;
  display: flex;
  gap: 16px;
  overflow: hidden;
}

.left-panel {
  flex: 0 0 40%;
  display: flex;
  flex-direction: column;
  min-width: 300px;
}

.right-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 300px;
}

.panel-card {
  flex: 1;
  display: flex;
  flex-direction: column;
  border: none;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  border-radius: 4px;
  overflow: hidden;
  background: var(--bg-color);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary);
}
.panel-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-tabs :deep(.el-tabs__header) {
  margin: 0;
  padding: 0 16px;
  background: var(--bg-color-overlay);
  border-bottom: 1px solid var(--border-color-lighter);
}

.panel-tabs :deep(.el-tabs__content) {
  flex: 1;
  padding: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.panel-tabs :deep(.el-tab-pane) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 表格样式统一化 */
:deep(.el-table) {
  font-size: 13px;
  border-radius: 0;
  overflow: hidden;
  border: none;
  box-shadow: none;
  flex: 1;
  width: 100%;
}

:deep(.el-table .el-table__header-wrapper) {
  background: var(--table-header-bg);
}

:deep(.el-table .el-table__row:hover) {
  background-color: var(--table-row-hover-bg);
}

:deep(.el-table .el-table__cell) {
  padding: 8px 12px;
  border-right: 1px solid var(--border-color-lighter);
  border-bottom: 1px solid var(--border-color-lighter);
}

:deep(.el-table .el-table__cell:last-child) {
  border-right: none;
}

:deep(.el-table .el-table__header .el-table__cell) {
  border-right: 1px solid var(--border-color-lighter);
  background: var(--bg-color-overlay);
  font-weight: 500;
  color: var(--text-secondary, #606266);
  font-size: 13px;
}

:deep(.el-table .el-table__header .el-table__cell:last-child) {
  border-right: none;
}

/* 空状态 */
.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
  color: var(--text-secondary);
  font-size: 13px;
  padding: 20px;
}

.empty-placeholder {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-color-page, #f5f7fa);
}

/* 进度条动画 */
:deep(.el-progress-bar__outer) {
  background: linear-gradient(90deg, #e8eef5 0%, #f0f4f8 100%);
  border-radius: 12px;
  overflow: hidden;
  height: 12px !important;
  box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.06);
}

:deep(.el-progress-bar__inner) {
  background: linear-gradient(90deg, #4facfe 0%, #00f2fe 50%, #4facfe 100%);
  background-size: 200% 100%;
  border-radius: 12px;
  animation: shimmer 2s ease-in-out infinite;
}

@keyframes shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}
</style>
