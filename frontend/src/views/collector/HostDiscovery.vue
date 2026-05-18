<template>
  <div class="host-discovery">
    <el-card class="input-card">
      <template #header>
        <div class="card-header">
          <span>主机发现（ICMP 探测）</span>
        </div>
      </template>

      <el-form :inline="true" @submit.prevent>
        <el-form-item label="网段">
          <el-input
            v-model="network"
            placeholder="例如：192.168.1.0/24"
            clearable
          />
        </el-form-item>
        <!-- Execution Mode removed as per user request -->
        <el-form-item label="超时(ms)">
          <el-input-number v-model="timeout" :min="200" :max="5000" />
        </el-form-item>
        <el-form-item label="并发数">
          <el-input-number v-model="maxWorkers" :min="10" :max="500" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="runDiscovery">
            {{ loading ? "扫描中..." : "开始扫描" }}
          </el-button>
          <el-button v-if="loading" @click="cancelScan">取消</el-button>
        </el-form-item>
      </el-form>

      <!-- 进度条和状态显示 -->
      <div v-if="loading || scanStatus" class="progress-section">
        <div class="status-info">
          <el-text type="primary" size="large">{{ scanStatus }}</el-text>
        </div>
        <el-progress
          :percentage="progressPercentage"
          :status="loading ? 'success' : 'success'"
          :stroke-width="8"
          class="progress-bar"
        >
          <template #default="{ percentage }">
            <span class="percentage-text">{{ percentage }}%</span>
          </template>
        </el-progress>
        <div class="progress-details">
          <el-text size="small" type="info">
            <span class="detail-label">目标主机:</span>
            <span class="detail-value">{{ totalHosts }}</span>
          </el-text>
          <el-text size="small" type="info">
            <span class="detail-label">已扫描:</span>
            <span class="detail-value">{{ scannedHosts }}</span>
          </el-text>
          <el-text size="small" type="success">
            <span class="detail-label">在线:</span>
            <span class="detail-value">{{ currentAlive }}</span>
          </el-text>
          <el-text size="small" type="danger">
            <span class="detail-label">离线:</span>
            <span class="detail-value">{{ currentDead }}</span>
          </el-text>
          <el-text
            v-if="loading && totalHosts > 0"
            size="small"
            type="primary"
            class="speed-indicator"
          >
            <span class="detail-label">⚡ 速度:</span>
            <span class="detail-value">{{ scanSpeed }} 主机/秒</span>
          </el-text>
        </div>
      </div>
    </el-card>

    <!-- 只有在有结果时才显示结果区域 -->
    <el-row v-if="hasResults" :gutter="16" class="result-row">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="result-header">
              <span>在线主机 ({{ alive.length }})</span>
              <el-button size="small" @click="exportResults('alive')"
                >导出</el-button
              >
            </div>
          </template>
          <el-table
            :data="alive.map((ip) => ({ ip }))"
            height="400"
            empty-text="暂无在线主机"
          >
            <el-table-column prop="ip" label="IP地址" width="180" />
            <el-table-column label="状态" align="center">
              <template #default>
                <el-tag type="success" size="small">在线</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="result-header">
              <span>不在线主机 ({{ dead.length }})</span>
              <el-button size="small" @click="exportResults('dead')"
                >导出</el-button
              >
            </div>
          </template>
          <el-table
            :data="dead.map((ip) => ({ ip }))"
            height="400"
            empty-text="暂无离线主机"
          >
            <el-table-column prop="ip" label="IP地址" width="180" />
            <el-table-column label="状态" align="center">
              <template #default>
                <el-tag type="danger" size="small">离线</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from "vue";
import { ElMessage } from "element-plus";
import { useOpsStore } from "@/stores/ops";

const opsStore = useOpsStore();
const network = ref("");
const timeout = ref(1000);
const maxWorkers = ref(100);
const currentOpId = ref(null);

const currentOp = computed(() =>
  currentOpId.value ? opsStore.getOp(currentOpId.value) : null
);
const loading = computed(
  () => currentOp.value && currentOp.value.status === "running"
);

// 扫描速度计算
const lastProcessed = ref(0);
const lastUpdateTime = ref(0);
const scanSpeed = ref(0);

watch(
  () => currentOp.value?.processed,
  (newProcessed) => {
    if (newProcessed && loading.value) {
      const now = Date.now();
      if (lastUpdateTime.value > 0) {
        const timeDiff = (now - lastUpdateTime.value) / 1000; // 秒
        const processedDiff = newProcessed - lastProcessed.value;
        if (timeDiff > 0) {
          scanSpeed.value = Math.round(processedDiff / timeDiff);
        }
      }
      lastProcessed.value = newProcessed;
      lastUpdateTime.value = now;
    }
  }
);

// 重置扫描速度
watch(loading, (isLoading) => {
  if (!isLoading) {
    lastProcessed.value = 0;
    lastUpdateTime.value = 0;
    scanSpeed.value = 0;
  } else {
    lastUpdateTime.value = Date.now();
  }
});

const progressPercentage = computed(() =>
  currentOp.value ? currentOp.value.progress : 0
);
const alive = computed(() => currentOp.value?.result?.alive || []);
const dead = computed(() => currentOp.value?.result?.dead || []);
const hasResults = computed(
  () => alive.value.length > 0 || dead.value.length > 0
);

const calculateHostCount = (networkCidr) => {
  try {
    const [, cidr] = networkCidr.split("/");
    const hostBits = 32 - parseInt(cidr);
    return Math.pow(2, hostBits) - 2;
  } catch {
    return 0;
  }
};

const totalHosts = computed(
  () =>
    currentOp.value?.total ??
    (network.value ? calculateHostCount(network.value) : 0)
);
const scannedHosts = computed(
  () =>
    currentOp.value?.processed ??
    Math.round(totalHosts.value * (progressPercentage.value / 100))
);
const currentAlive = computed(() => alive.value.length);
const currentDead = computed(() => dead.value.length);
const scanStatus = computed(() => {
  if (!currentOp.value) return "";
  if (currentOp.value.status === "running") return "正在扫描...";
  if (currentOp.value.status === "completed") {
    if (totalHosts.value === 0) return "扫描完成 (未发现目标主机)";
    return "扫描完成";
  }
  if (currentOp.value.status === "failed") return "扫描失败";
  return "";
});

const runDiscovery = async () => {
  if (!network.value) {
    ElMessage.error("请输入网段，例如 192.168.1.0/24");
    return;
  }
  const id = await opsStore.startHostDiscovery(network.value, {
    timeout: timeout.value,
    max_workers: maxWorkers.value,
  });
  currentOpId.value = id;
};

const cancelScan = () => {
  if (currentOpId.value) opsStore.cancelOp(currentOpId.value);
};

const exportResults = (type) => {
  const data = type === "alive" ? alive.value : dead.value;
  if (data.length === 0) {
    ElMessage.warning("没有数据可导出");
    return;
  }
  const content = data.join("\n");
  const blob = new Blob([content], { type: "text/plain" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${type}_hosts_${network.value.replace("/", "_")}.txt`;
  a.click();
  URL.revokeObjectURL(url);
};

onMounted(() => {
  const latest = opsStore.opsByType("hostDiscovery")[0];
  if (latest) currentOpId.value = latest.id;
});
</script>

<style scoped>
/* 简约大气的整体布局 */
.host-discovery {
  padding: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 卡片样式 - 去除多余装饰 */
:deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid #e4e7ed;
  margin-bottom: 0;
}

:deep(.el-card__header) {
  padding: 16px 24px;
  border-bottom: 1px solid var(--card-border);
  background: var(--card-header-bg);
}

:deep(.el-card__body) {
  padding: 20px 24px;
}

/* 卡片头部 - 简化设计 */
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
  color: var(--text-primary);
  font-size: 14px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
  color: var(--text-primary);
  font-size: 14px;
}

/* 输入区域 */
.input-card {
  flex-shrink: 0;
}

/* 进度区域 - 简约优化版 */
.progress-section {
  margin-top: 24px;
  padding: 0 12px;
  /* 移除背景色和边框，更简约 */
  background: transparent;
  border: none;
  box-shadow: none;
  flex-shrink: 0;
  position: relative;
}

/* 移除之前的装饰性伪元素 */
.progress-section::before {
  display: none;
}

.status-info {
  margin-bottom: 8px;
  text-align: left;
  display: flex;
  align-items: center;
  justify-content: space-between; /* 两端对齐 */
}

.progress-bar {
  margin-bottom: 16px;
}

:deep(.el-progress-bar__outer) {
  background-color: #f0f2f5;
  border-radius: 100px; /* 全圆角 */
  overflow: hidden;
  height: 10px !important; /* 更细 */
  box-shadow: none;
}

:deep(.el-progress-bar__inner) {
  /* 纯色或柔和渐变 */
  background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%);
  border-radius: 100px;
  box-shadow: none;
  transition: width 0.3s ease;
  position: relative;
  /* 移除动画，更稳重 */
  animation: none;
}

/* 移除光效 */
:deep(.el-progress-bar__inner)::after {
  display: none;
}

:deep(.el-progress__text) {
  font-size: 14px !important;
  font-weight: 600;
  color: #3b82f6;
  text-shadow: none;
  min-width: 40px !important;
  margin-left: 12px;
}

.percentage-text {
  font-size: 14px;
  font-weight: 600;
  color: #3b82f6;
  text-shadow: none;
}

.progress-details {
  display: flex;
  gap: 24px;
  align-items: center;
  color: #64748b;
  font-size: 13px;
  background: #f8fafc; /* 底部轻微背景条 */
  padding: 12px 16px;
  border-radius: 6px;
}

.detail-label {
  font-weight: 400;
  color: #64748b;
  margin-right: 6px;
}

.detail-value {
  font-weight: 600;
  color: #334155;
  font-size: 14px;
}

/* 状态文字优化 */
.status-info .el-text--large {
  font-size: 15px;
  font-weight: 500;
  color: #1e293b;
}

.speed-indicator {
  margin-left: auto; /* 靠右 */
  padding: 0;
  background: transparent;
  border: none;
}

.speed-indicator .detail-label {
  color: #0ea5e9;
}

.speed-indicator .detail-value {
  color: #0284c7;
  font-weight: 600;
}

/* 结果区域 - 充分利用空间 */
.result-row {
  flex: 1;
  display: flex;
  margin-top: 0;
  min-height: 0;
}

.result-row .el-col {
  display: flex;
  flex-direction: column;
}

.result-row :deep(.el-card) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.result-row :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 0;
}

/* 表格样式 - 简洁设计 */
:deep(.el-table) {
  border: none;
  border-radius: 0;
  flex: 1;
}

:deep(.el-table .el-table__header .el-table__cell) {
  background-color: var(--table-header-bg);
  font-weight: 500;
  font-size: 13px;
  padding: 8px 12px;
  border-right: 1px solid var(--card-border);
}

:deep(.el-table .el-table__body .el-table__cell) {
  padding: 8px 12px;
  border-right: 1px solid var(--card-border);
  font-size: 13px;
}

:deep(.el-table .el-table__body .el-table__row:hover > .el-table__cell) {
  background-color: var(--table-row-hover-bg);
}

:deep(.el-table .el-table__cell:last-child) {
  border-right: none;
}

/* 状态标签 */
:deep(.el-tag) {
  font-weight: normal;
  padding: 2px 6px;
  border-radius: 2px;
  font-size: 11px;
}

/* 表单样式 - 紧凑布局 */
:deep(.el-form-item) {
  margin-bottom: 12px;
}

:deep(.el-form-item__label) {
  font-weight: normal;
  color: var(--text-secondary);
  font-size: 13px;
}

:deep(.el-input__wrapper) {
  border-radius: 3px;
}

:deep(.el-input-number .el-input__wrapper) {
  border-radius: 3px;
}

/* 按钮样式 */
:deep(.el-button) {
  border-radius: 3px;
  font-size: 13px;
  padding: 6px 12px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  :deep(.el-card__header) {
    padding: 12px 16px;
  }

  :deep(.el-card__body) {
    padding: 16px;
  }

  .card-header,
  .result-header {
    flex-direction: column;
    gap: 8px;
    align-items: flex-start;
    font-size: 13px;
  }

  :deep(.el-table .el-table__header .el-table__cell),
  :deep(.el-table .el-table__body .el-table__cell) {
    padding: 6px 8px;
    font-size: 12px;
  }

  .result-row {
    flex-direction: column;
  }
}

@media (max-width: 480px) {
  :deep(.el-form--inline .el-form-item) {
    display: block;
    margin-right: 0;
    margin-bottom: 10px;
  }

  :deep(.el-form--inline .el-form-item__content) {
    margin-left: 0 !important;
  }

  :deep(.el-button) {
    padding: 8px 12px;
    font-size: 12px;
  }
}
</style>
