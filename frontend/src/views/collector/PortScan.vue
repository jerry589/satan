<template>
  <div class="port-scan">
    <el-card class="input-card">
      <template #header>
        <div class="card-header">
          <span>端口扫描（TCP 探测）</span>
        </div>
      </template>

      <el-form :inline="true" @submit.prevent>
        <el-form-item label="目标IP">
          <el-input
            v-model="target"
            placeholder="例如：192.168.1.1"
            clearable
          />
        </el-form-item>
        <el-form-item label="端口范围">
          <el-input
            v-model="ports"
            placeholder="例如：1-1000 或 80,443,8080"
            clearable
          />
        </el-form-item>
        <el-form-item>
          <el-button-group>
            <el-button size="small" @click="setPortRange('1-1000')"
              >常用端口</el-button
            >
            <el-button size="small" @click="setPortRange('1-65535')"
              >全端口扫描</el-button
            >
            <el-button
              size="small"
              @click="setPortRange('80,443,8080,8443,3389,22,21,25,53')"
              >Web服务</el-button
            >
          </el-button-group>
        </el-form-item>
        <el-form-item label="超时(ms)">
          <el-input-number v-model="timeout" :min="200" :max="5000" />
        </el-form-item>
        <el-form-item label="并发数">
          <el-input-number v-model="maxWorkers" :min="10" :max="1000" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="runPortScan">
            {{ loading ? "扫描中..." : "开始扫描" }}
          </el-button>
          <el-button v-if="loading" @click="cancelScan">取消</el-button>
        </el-form-item>
      </el-form>

      <!-- 扫描提示 -->
      <div v-if="ports === '1-65535'" class="scan-warning">
        <el-alert
          title="全端口扫描提醒"
          type="warning"
          :closable="false"
          show-icon
        >
          <template #default>
            全端口扫描将测试 65535
            个端口，建议设置较高的并发数（500-1000）以提高扫描速度。
            预计扫描时间：{{ estimatedTime }}
          </template>
        </el-alert>
      </div>

      <!-- 进度条和状态显示 -->
      <div v-if="loading || scanStatus" class="progress-section">
        <div class="status-info">
          <span class="status-text">{{ scanStatus }}</span>
          <el-tag
            v-if="loading"
            type="success"
            size="small"
            effect="plain"
            class="status-tag"
          >
            <el-icon class="is-loading"><Loading /></el-icon> 实时扫描中
          </el-tag>
        </div>
        <el-progress
          :percentage="progressPercentage"
          :stroke-width="22"
          :text-inside="true"
          status="success"
          class="progress-bar"
          :indeterminate="loading && progressPercentage === 0"
        />
        <div class="progress-details">
          <el-text size="small" type="info">
            <span class="detail-label">目标端口:</span>
            <span class="detail-value">{{ totalPorts }}</span>
          </el-text>
          <el-text size="small" type="info">
            <span class="detail-label">已扫描:</span>
            <span class="detail-value">{{ scannedPorts }}</span>
          </el-text>
          <el-text size="small" type="success">
            <span class="detail-label">开放:</span>
            <span class="detail-value">{{ currentOpen }}</span>
          </el-text>
          <el-text size="small" type="danger">
            <span class="detail-label">关闭:</span>
            <span class="detail-value">{{ currentClosed }}</span>
          </el-text>
          <el-text
            v-if="loading && totalPorts > 0"
            size="small"
            type="primary"
            class="speed-indicator"
          >
            <span class="detail-label">⚡ 速度:</span>
            <span class="detail-value">{{ scanSpeed }} 端口/秒</span>
          </el-text>
        </div>
      </div>
    </el-card>

    <!-- 只有在有结果时才显示结果区域 -->
    <el-row v-if="hasResults" :gutter="16" class="result-row">
      <el-col :span="12">
        <el-card class="result-card">
          <template #header>
            <div class="card-header">
              <span>开放端口 ({{ openPorts.length }})</span>
              <el-button size="small" @click="exportResults('open')"
                >导出</el-button
              >
            </div>
          </template>
          <el-table
            :data="paginatedOpenPorts"
            stripe
            style="width: 100%"
            max-height="400"
          >
            <el-table-column prop="port" label="端口" width="100" />
            <el-table-column prop="service" label="服务" width="120" />
            <el-table-column label="状态" align="center">
              <template #default>
                <el-tag type="success" size="small">开放</el-tag>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="openPortsTotal > 1" class="pagination-wrapper">
            <el-pagination
              v-model:current-page="openPortsPage"
              :page-size="pageSize"
              :total="openPorts.length"
              layout="prev, pager, next, jumper, total"
              small
            />
          </div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card class="result-card">
          <template #header>
            <div class="card-header">
              <span>关闭端口 ({{ closedPorts.length }})</span>
              <el-button size="small" @click="exportResults('closed')"
                >导出</el-button
              >
            </div>
          </template>
          <el-table
            :data="paginatedClosedPorts"
            stripe
            style="width: 100%"
            max-height="400"
          >
            <el-table-column prop="port" label="端口" width="100" />
            <el-table-column prop="service" label="服务" width="120" />
            <el-table-column label="状态" align="center">
              <template #default>
                <el-tag type="danger" size="small">关闭</el-tag>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="closedPortsTotal > 1" class="pagination-wrapper">
            <el-pagination
              v-model:current-page="closedPortsPage"
              :page-size="pageSize"
              :total="closedPorts.length"
              layout="prev, pager, next, jumper, total"
              small
            />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from "vue";
import { ElMessage } from "element-plus";
import { Loading } from "@element-plus/icons-vue";
import { useOpsStore } from "@/stores/ops";

const opsStore = useOpsStore();
const target = ref("");
const ports = ref("");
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

// 分页相关
const openPortsPage = ref(1);
const closedPortsPage = ref(1);
const pageSize = ref(100); // 每页显示100个端口
const maxDisplayPorts = ref(10000); // 最大显示10000个端口

// 进度与状态
const scanStatus = computed(() => {
  if (!currentOp.value) return "";
  if (currentOp.value.status === "running") return "正在扫描...";
  if (currentOp.value.status === "completed") return "扫描完成";
  if (currentOp.value.status === "failed") return "扫描失败";
  return "";
});
const totalPorts = computed(
  () => currentOp.value?.total ?? calculatePortCount(ports.value)
);
const scannedPorts = computed(
  () =>
    currentOp.value?.processed ??
    Math.round(totalPorts.value * ((currentOp.value?.progress || 0) / 100))
);

// 计算属性
const progressPercentage = computed(() => currentOp.value?.progress || 0);

const rawOpen = computed(() => currentOp.value?.result?.open || []);
const rawClosed = computed(() => currentOp.value?.result?.closed || []);
const currentOpen = computed(() => rawOpen.value.length);
const currentClosed = computed(() => rawClosed.value.length);
const openPorts = computed(() => {
  const totalResultPorts = rawOpen.value.length + rawClosed.value.length;
  if (totalResultPorts > maxDisplayPorts.value) {
    const openLimit = Math.min(
      rawOpen.value.length,
      Math.floor(maxDisplayPorts.value * 0.3)
    );
    return rawOpen.value.slice(0, openLimit);
  }
  return rawOpen.value;
});
const closedPorts = computed(() => {
  const totalResultPorts = rawOpen.value.length + rawClosed.value.length;
  if (totalResultPorts > maxDisplayPorts.value) {
    const openLimit = Math.min(
      rawOpen.value.length,
      Math.floor(maxDisplayPorts.value * 0.3)
    );
    const closedLimit = maxDisplayPorts.value - openLimit;
    return rawClosed.value.slice(0, closedLimit);
  }
  return rawClosed.value;
});
const hasResults = computed(
  () => openPorts.value.length > 0 || closedPorts.value.length > 0
);

// 分页显示的数据
const paginatedOpenPorts = computed(() => {
  const start = (openPortsPage.value - 1) * pageSize.value;
  const end = start + pageSize.value;
  return openPorts.value.slice(start, end);
});

const paginatedClosedPorts = computed(() => {
  const start = (closedPortsPage.value - 1) * pageSize.value;
  const end = start + pageSize.value;
  return closedPorts.value.slice(start, end);
});

// 分页总数
const openPortsTotal = computed(() =>
  Math.ceil(openPorts.value.length / pageSize.value)
);
const closedPortsTotal = computed(() =>
  Math.ceil(closedPorts.value.length / pageSize.value)
);

// 估算扫描时间
const estimatedTime = computed(() => {
  if (ports.value !== "1-65535") return "";

  const portCount = 65535;
  const timeoutSec = timeout.value / 1000;
  const workers = maxWorkers.value;

  // 估算时间：端口数 / 并发数 * 超时时间
  const estimatedSeconds = Math.ceil((portCount / workers) * timeoutSec);

  if (estimatedSeconds < 60) {
    return `约 ${estimatedSeconds} 秒`;
  } else if (estimatedSeconds < 3600) {
    const minutes = Math.ceil(estimatedSeconds / 60);
    return `约 ${minutes} 分钟`;
  } else {
    const hours = Math.ceil(estimatedSeconds / 3600);
    return `约 ${hours} 小时`;
  }
});

// 计算端口数量
const calculatePortCount = (portsParam) => {
  if (!portsParam) return 20; // 默认常见端口数量

  try {
    if (portsParam.includes("-")) {
      const [start, end] = portsParam.split("-").map((p) => parseInt(p.trim()));
      return end - start + 1;
    } else if (portsParam.includes(",")) {
      return portsParam.split(",").length;
    } else {
      return 1;
    }
  } catch {
    return 20;
  }
};

// 设置端口范围的快捷方法
const setPortRange = (range) => {
  ports.value = range;

  // 根据端口范围自动调整参数
  if (range === "1-65535") {
    // 全端口扫描，建议更高的并发数和较短的超时
    maxWorkers.value = 800;
    timeout.value = 500;
    ElMessage.info("已设置全端口扫描，自动优化了并发数和超时参数");
  } else if (range === "1-1000") {
    // 常用端口，使用默认参数
    maxWorkers.value = 200;
    timeout.value = 1000;
  } else {
    maxWorkers.value = 50;
    timeout.value = 2000;
  }
};

const runPortScan = async () => {
  if (!target.value) {
    ElMessage.error("请输入目标IP地址，例如 192.168.1.1");
    return;
  }
  const id = await opsStore.startPortScan(target.value, {
    ports: ports.value,
    timeout: timeout.value,
    max_workers: maxWorkers.value,
  });
  currentOpId.value = id;
};

const cancelScan = () => {
  if (currentOpId.value) opsStore.cancelOp(currentOpId.value);
};

onMounted(() => {
  const latest = opsStore.opsByType("portScan")[0];
  if (latest) currentOpId.value = latest.id;
});

// 导出结果
const exportResults = (type) => {
  const data = type === "open" ? openPorts.value : closedPorts.value;
  if (data.length === 0) {
    ElMessage.warning("没有数据可导出");
    return;
  }

  const content = data
    .map((item) => `${item.port}\t${item.service || "unknown"}\t${item.status}`)
    .join("\n");
  const blob = new Blob([`端口\t服务\t状态\n${content}`], {
    type: "text/plain",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${type}_ports_${target.value.replace(/\./g, "_")}.txt`;
  a.click();
  URL.revokeObjectURL(url);

  ElMessage.success(
    `已导出 ${data.length} 条${type === "open" ? "开放" : "关闭"}端口记录`
  );
};
</script>

<style scoped>
/* 简约大气的整体布局 */
.port-scan {
  padding: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 卡片样式 - 去除多余装饰 */
.input-card,
.result-card {
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid var(--card-border);
  overflow: hidden;
}

.input-card {
  margin-bottom: 0;
  flex-shrink: 0;
}

/* 卡片头部样式 */
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
  color: var(--text-primary);
  font-size: 14px;
}

/* 表单样式 */
:deep(.el-form) {
  margin-bottom: 0;
}

:deep(.el-form-item) {
  margin-bottom: 12px;
  margin-right: 16px;
}

:deep(.el-form-item__label) {
  font-weight: normal;
  color: var(--text-secondary, #606266);
  font-size: 13px;
}

:deep(.el-input) {
  border-radius: 3px;
}

:deep(.el-input__wrapper) {
  box-shadow: none;
  border: 1px solid #dcdfe6;
  transition: all 0.2s;
  padding: 0 8px;
}

:deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--card-border) inset;
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--accent, #409eff) inset;
}

/* 按钮组样式 */
:deep(.el-button-group) {
  border-radius: 3px;
  overflow: hidden;
}

:deep(.el-button) {
  border-radius: 3px;
  font-weight: normal;
  font-size: 13px;
  padding: 6px 12px;
  transition: all 0.2s ease;
}

:deep(.el-button:hover) {
  transform: none;
}

/* 进度区域样式 - 优化版 */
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
  margin-bottom: 16px;
  text-align: left;
  display: flex;
  align-items: center;
  gap: 12px;
}

.progress-bar {
  margin-bottom: 12px;
}

.progress-details {
  text-align: left;
  font-size: 13px;
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: center;
  color: #64748b;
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

.speed-indicator {
  padding: 4px 12px;
  background: linear-gradient(135deg, #e0f2fe 0%, #dbeafe 100%);
  border-radius: 6px;
  border: 1px solid #bae6fd;
}

.speed-indicator .detail-label {
  color: #0369a1;
}

.speed-indicator .detail-value {
  color: #0c4a6e;
  font-weight: 800;
}

.status-text {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.status-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}
</style>