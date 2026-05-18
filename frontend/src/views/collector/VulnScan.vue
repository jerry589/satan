<template>
  <div class="vuln-scan-container">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>漏洞扫描</span>
        </div>
      </template>

      <el-form :model="form" label-width="100px" class="scan-form">
        <el-form-item label="目标类型">
          <el-radio-group v-model="targetMode" size="default">
            <el-radio-button label="single">单目标</el-radio-button>
            <el-radio-button label="file">批量文件</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item v-if="targetMode === 'single'" label="目标 URL">
          <el-input
            v-model="form.target"
            placeholder="请输入目标 URL (e.g. http://example.com)"
            clearable
          >
            <template #prefix>
              <el-icon><Link /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item v-else label="目标文件">
          <el-upload
            class="upload-demo"
            action=""
            :auto-upload="false"
            :limit="1"
            :on-change="handleTargetFileChange"
            :on-remove="handleTargetFileRemove"
            accept=".txt"
            :show-file-list="true"
          >
            <el-button type="primary" plain size="default" :icon="UploadFilled"
              >点击上传 TXT 文件</el-button
            >
            <template #tip>
              <div
                class="el-upload__tip"
                style="display: inline-block; margin-left: 10px; margin-top: 0"
              >
                每行一个目标地址
              </div>
            </template>
          </el-upload>
        </el-form-item>

        <el-form-item label="模板来源">
          <el-radio-group v-model="templateSource" size="default">
            <el-radio-button label="local">本地路径 (推荐)</el-radio-button>
            <el-radio-button label="upload">上传文件夹</el-radio-button>
          </el-radio-group>
          <div class="form-tip">
            本地部署请使用本地路径模式，直接读取服务器上的模板文件，速度最快。
          </div>
        </el-form-item>

        <el-form-item v-if="templateSource === 'local'" label="模板路径">
          <el-input
            v-model="templatePath"
            placeholder="请输入后端服务器上的模板绝对路径 (例如 D:\nuclei-templates)"
            clearable
          >
            <template #prefix>
              <el-icon><Folder /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item v-else label="上传模板">
          <div class="template-row">
            <div class="template-input-wrapper">
              <el-input
                v-model="templateFolderName"
                placeholder="请选择模板文件夹"
                readonly
              >
                <template #prefix>
                  <el-icon><Folder /></el-icon>
                </template>
                <template #append>
                  <el-button :icon="FolderOpened" @click="openTemplateFolder">
                    选择文件夹
                  </el-button>
                </template>
              </el-input>
              <input
                ref="templateFolderInput"
                type="file"
                webkitdirectory
                directory
                multiple
                accept=".yml,.yaml"
                @change="handleTemplateFolderChange"
                style="display: none"
              />
            </div>

            <transition name="el-fade-in">
              <div v-if="templateCount !== null" class="template-status-card">
                <el-progress
                  type="circle"
                  :percentage="templateProgress"
                  :width="40"
                  :stroke-width="4"
                  :show-text="false"
                  :status="templateProgress === 100 ? 'success' : ''"
                />
                <div class="template-info">
                  <div class="info-primary">
                    <span class="count">{{ templateLoadedCount }}</span>
                    <span class="separator">/</span>
                    <span class="total">{{ templateTotalCount }}</span>
                    <span class="unit">YAML</span>
                  </div>
                  <div class="info-secondary">
                    <span class="percentage">{{ templateProgress }}%</span>
                    <el-button
                      v-if="templateCount > 0"
                      type="primary"
                      link
                      size="small"
                      @click="templateListVisible = true"
                    >
                      查看详情
                    </el-button>
                  </div>
                </div>
              </div>
            </transition>
          </div>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            @click="handleScan"
            :loading="loading && !scanTaskId"
            :disabled="loading"
            icon="Search"
          >
            {{ loading ? "扫描中..." : "开始扫描" }}
          </el-button>
          <el-button
            v-if="lastError && !loading"
            type="warning"
            plain
            @click="handleScan"
            style="margin-left: 10px"
          >
            重试
          </el-button>
          <el-button
            v-if="lastError"
            type="danger"
            link
            @click="errorDialogVisible = true"
            style="margin-left: 10px"
          >
            查看详细日志
          </el-button>
        </el-form-item>
      </el-form>

      <div
        v-if="loading && scanTaskId"
        style="margin-top: 20px; padding: 0 20px"
      >
        <div style="display: flex; align-items: center; margin-bottom: 10px">
          <el-progress
            :percentage="scanProgress"
            :status="scanProgress === 100 ? 'success' : ''"
            :format="progressFormat"
            :stroke-width="18"
            text-inside
            style="flex: 1; margin-right: 15px"
          />
          <el-button
            type="warning"
            size="small"
            :icon="isPaused ? VideoPlay : VideoPause"
            @click="handlePauseResume"
            circle
          />
          <el-button
            type="danger"
            size="small"
            :icon="CircleClose"
            @click="handleCancel"
            circle
            style="margin-left: 10px"
          />
        </div>

        <div style="color: #666; font-size: 14px; text-align: center">
          {{ scanStatus }}
        </div>
        <div class="scan-metrics">
          <div>已用时间：{{ elapsedText }}</div>
          <div>剩余时间：{{ remainingText }}</div>
          <div>扫描进度：{{ scannedText }}</div>
          <div>当前帧率：{{ fpsValue }}</div>
        </div>
      </div>

      <div v-if="result" class="scan-result">
        <el-divider />
        <el-alert
          :title="`扫描完成：共扫描 ${
            result.scanned_targets || 0
          } 个目标，加载 ${result.loaded_templates || 0} 个 YAML 模板，发现 ${
            result.findings ? result.findings.length : 0
          } 个漏洞`"
          :type="
            (result.findings ? result.findings.length : 0) > 0
              ? 'warning'
              : 'success'
          "
          :closable="false"
          show-icon
          style="margin-bottom: 20px"
        />

        <el-table :data="result.findings" border stripe style="width: 100%">
          <el-table-column
            prop="target"
            label="目标"
            width="220"
            show-overflow-tooltip
          />
          <el-table-column
            prop="template_id"
            label="Template ID"
            width="180"
            show-overflow-tooltip
          />
          <el-table-column
            prop="name"
            label="名称"
            width="200"
            show-overflow-tooltip
          />
          <el-table-column prop="severity" label="等级" width="100">
            <template #default="scope">
              <el-tag
                :type="getSeverityType(scope.row.severity)"
                effect="dark"
                size="small"
                >{{ scope.row.severity }}</el-tag
              >
            </template>
          </el-table-column>
          <el-table-column
            prop="file"
            label="文件"
            width="150"
            show-overflow-tooltip
          />
          <el-table-column
            prop="description"
            label="描述"
            min-width="200"
            show-overflow-tooltip
          />
        </el-table>
      </div>
    </el-card>

    <!-- Template List Dialog -->
    <el-dialog
      v-model="templateListVisible"
      title="YAML 模板列表"
      width="600px"
      :close-on-click-modal="false"
    >
      <el-table
        :data="templateList.map((t) => ({ path: t }))"
        height="400"
        stripe
        border
      >
        <el-table-column prop="path" label="文件路径" show-overflow-tooltip />
      </el-table>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="templateListVisible = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
    <el-dialog
      v-model="errorDialogVisible"
      title="扫描错误日志"
      width="640px"
      :close-on-click-modal="false"
    >
      <el-input v-model="lastErrorDetail" type="textarea" :rows="12" readonly />
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="errorDialogVisible = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onUnmounted, onMounted, watch } from "vue";
import {
  vulnScan,
  getVulnTaskStatus,
  pauseResumeVulnTask,
  cancelVulnTask,
} from "@/services/collector";
import { csrf } from "@/services/auth";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  Folder,
  Link,
  UploadFilled,
  FolderOpened,
  VideoPause,
  VideoPlay,
  Document,
  CircleClose,
} from "@element-plus/icons-vue";

const loading = ref(false);
const form = reactive({
  target: "",
});
const targetMode = ref("single");
const templateSource = ref("local");
const targetFile = ref(null);
const templatePath = ref("");
const templateFolderName = ref("");
const templateCount = ref(null);
const templateList = ref([]);
const templateListVisible = ref(false);
const result = ref(null);
const templateFiles = ref([]);
const templateFolderInput = ref(null);
const templateContents = ref([]);
const templateLoading = ref(false);
const lastError = ref("");
const lastErrorDetail = ref("");
const errorDialogVisible = ref(false);
const scanProgress = ref(0);
const scanStatus = ref("");
const scanTaskId = ref(null);
const scanStats = ref({
  loaded_templates: 0,
  scanned_targets: 0,
  findings_count: 0,
  total_templates: 0,
  scanned_templates: 0,
  total_scans: 0,
});
const pollErrorCount = ref(0);
const isPaused = ref(false);
let pollTimer = null;
const scanStartAt = ref(null);
const now = ref(Date.now());
const fpsValue = ref("--");
let fpsRafId = null;
let fpsLastTime = 0;
let fpsFrameCount = 0;

const progressFormat = (percentage) => {
  return percentage === 100 ? "完成" : `${percentage}%`;
};

const formatDuration = (seconds) => {
  if (!Number.isFinite(seconds) || seconds < 0) return "--";
  const s = Math.floor(seconds);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = s % 60;
  if (h > 0) return `${h}小时${m}分钟${r}秒`;
  if (m > 0) return `${m}分钟${r}秒`;
  return `${r}秒`;
};

const templateLoadedCount = computed(() => templateContents.value.length);
const templateTotalCount = computed(() => templateFiles.value.length);
const templateProgress = computed(() => {
  if (!templateTotalCount.value) return 0;
  return Math.min(
    100,
    Math.round((templateLoadedCount.value / templateTotalCount.value) * 100)
  );
});

const elapsedSeconds = computed(() => {
  if (!scanStartAt.value) return 0;
  return (Date.now() - scanStartAt.value) / 1000;
});

const remainingSeconds = computed(() => {
  if (!scanStartAt.value || scanProgress.value <= 0) return 0;
  const elapsed = elapsedSeconds.value;
  return (elapsed * (100 - scanProgress.value)) / scanProgress.value;
});

const elapsedText = computed(() => formatDuration(elapsedSeconds.value));
const remainingText = computed(() => formatDuration(remainingSeconds.value));
const scannedText = computed(() => {
  const scanned = scanStats.value.scanned_templates || 0;
  const total = scanStats.value.total_scans || 0;
  if (!total) {
    if (scanStats.value.total_templates > 0) {
      return `加载模板中...`;
    }
    return "准备中...";
  }
  const percent = Math.round((scanned / total) * 100);
  return `${scanned} / ${total} (${percent}%)`;
});

const startFpsMonitor = () => {
  if (fpsRafId) return;
  fpsLastTime = performance.now();
  fpsFrameCount = 0;
  const tick = (now) => {
    fpsFrameCount += 1;
    const delta = now - fpsLastTime;
    if (delta >= 1000) {
      const fps = Math.round((fpsFrameCount * 1000) / delta);
      fpsValue.value = fps;
      fpsFrameCount = 0;
      fpsLastTime = now;
    }
    fpsRafId = requestAnimationFrame(tick);
  };
  fpsRafId = requestAnimationFrame(tick);
};

const stopFpsMonitor = () => {
  if (fpsRafId) {
    cancelAnimationFrame(fpsRafId);
    fpsRafId = null;
  }
  fpsValue.value = "--";
};

const openTemplateFolder = () => {
  if (templateFolderInput.value) {
    templateFolderInput.value.value = "";
    templateFolderInput.value.click();
  }
};

const handleTemplateFolderChange = async (event) => {
  const files = Array.from(event.target.files || []);
  const yamlFiles = files.filter((file) => /\.(ya?ml)$/i.test(file.name || ""));
  templateFiles.value = yamlFiles;
  templateCount.value = yamlFiles.length;
  templateList.value = yamlFiles.map(
    (file) => file.webkitRelativePath || file.name
  );
  templateContents.value = [];
  templateLoading.value = true;
  try {
    if (yamlFiles.length > 0) {
      const first = yamlFiles[0].webkitRelativePath || yamlFiles[0].name;
      templateFolderName.value = first.split("/")[0] || first;
      for (const file of yamlFiles) {
        const content = await file.text();
        templateContents.value.push({
          path: file.webkitRelativePath || file.name,
          content,
        });
      }
    } else {
      templateFolderName.value = "";
      ElMessage.warning("未发现 YAML 文件");
    }
  } finally {
    templateLoading.value = false;
  }
};

const handleTargetFileChange = (file) => {
  targetFile.value = file.raw;
};

const handleTargetFileRemove = () => {
  targetFile.value = null;
};

const submitScan = async (retryOnce = false) => {
  const payload = {
    target: targetMode.value === "single" ? form.target : null,
    targetFile: targetMode.value === "file" ? targetFile.value : null,
  };

  if (templateSource.value === "upload" && templateFiles.value.length > 0) {
    payload.templateFiles = templateFiles.value;
  } else {
    payload.templatePath = templatePath.value;
  }

  try {
    const res = await vulnScan(payload, { timeout: 180000 });
    if (res.code === 0) {
      const taskId = res.data.taskId || res.data.task_id;
      if (taskId) {
        scanTaskId.value = taskId;
        localStorage.setItem("vuln_scan_task_id", scanTaskId.value);
        pollTask();
      } else {
        result.value = res.data;
        loading.value = false;
        scanStartAt.value = null;
        if (res.data.findings && res.data.findings.length > 0) {
          ElMessage.warning(`发现 ${res.data.findings.length} 个潜在漏洞`);
        } else {
          ElMessage.success("扫描完成，未发现漏洞");
        }
      }
      return;
    }
    throw new Error(res.message || "扫描失败");
  } catch (err) {
    loading.value = false;
    scanStartAt.value = null;
    throw err;
  }
};

const handleScan = async () => {
  if (targetMode.value === "single" && !form.target) {
    ElMessage.warning("请填写目标 URL");
    return;
  }
  if (targetMode.value === "file" && !targetFile.value) {
    ElMessage.warning("请上传目标文件");
    return;
  }

  if (templateSource.value === "local" && !templatePath.value) {
    ElMessage.warning("请输入模板绝对路径");
    return;
  }

  if (templateSource.value === "upload" && !templateFiles.value.length) {
    ElMessage.warning("请选择模板文件夹");
    return;
  }
  localStorage.removeItem("vuln_scan_task_id");
  result.value = null;
  scanTaskId.value = null;
  scanProgress.value = 0;
  scanStatus.value = "正在初始化...";
  isPaused.value = false;
  scanStartAt.value = Date.now();
  loading.value = true;
  lastError.value = "";
  lastErrorDetail.value = "";

  scanStats.value = {
    loaded_templates: 0,
    scanned_targets: 0,
    findings_count: 0,
    total_templates: 0,
    scanned_templates: 0,
    total_scans: 0,
  };

  try {
    await submitScan(false);
  } catch (err) {
    const message = err?.message || "请求失败";
    if (message.includes("Failed to fetch")) {
      try {
        await csrf();
        await submitScan(true);
        return;
      } catch (retryErr) {
        lastError.value = "扫描请求失败";
        lastErrorDetail.value = retryErr?.message || "请求失败";
        ElMessage.error(
          lastErrorDetail.value.includes("Failed to fetch")
            ? "无法连接后端服务，请检查后端是否启动与代理配置"
            : lastErrorDetail.value
        );
        loading.value = false;
        scanStartAt.value = null;
        return;
      }
    }
    lastError.value = "扫描请求失败";
    lastErrorDetail.value = message;
    ElMessage.error(
      lastErrorDetail.value.includes("Failed to fetch")
        ? "无法连接后端服务，请检查后端是否启动与代理配置"
        : lastErrorDetail.value
    );
    loading.value = false;
    scanStartAt.value = null;
  }
};

const pollTask = async () => {
  if (!scanTaskId.value) return;

  try {
    const res = await getVulnTaskStatus(scanTaskId.value);
    pollErrorCount.value = 0;

    if (res.code === 0) {
      const task = res.data;
      now.value = Date.now();
      scanProgress.value = task.progress;
      if (task.data) {
        scanStats.value = {
          loaded_templates: task.data.loaded_templates || 0,
          scanned_targets: task.data.scanned_targets || 0,
          findings_count: task.data.findings_count || 0,
          total_templates: task.data.total_templates || 0,
          scanned_templates: task.data.scanned_templates || 0,
          total_scans: task.data.total_scans || 0,
        };
        if (task.data.findings) {
        }
      }

      scanStatus.value = task.message;
      isPaused.value = task.status === "paused";

      if (task.status === "completed") {
        result.value = task.data;
        loading.value = false;
        scanTaskId.value = null;
        localStorage.removeItem("vuln_scan_task_id");
        scanStartAt.value = null;
        ElMessage.success("扫描完成");
        if (result.value.findings && result.value.findings.length > 0) {
          ElMessage.warning(`发现 ${result.value.findings.length} 个潜在漏洞`);
        }
      } else if (task.status === "failed") {
        loading.value = false;
        scanTaskId.value = null;
        localStorage.removeItem("vuln_scan_task_id");
        scanStartAt.value = null;
        lastError.value = "扫描失败";
        lastErrorDetail.value = task.message || "扫描失败";
        if (
          task.data &&
          Array.isArray(task.data.logs) &&
          task.data.logs.length
        ) {
          lastErrorDetail.value = task.data.logs.join("\n");
        }
        ElMessage.error(lastErrorDetail.value);
      } else if (task.status === "cancelled") {
        loading.value = false;
        scanTaskId.value = null;
        localStorage.removeItem("vuln_scan_task_id");
        scanStartAt.value = null;
        scanStatus.value = "已取消";
        ElMessage.warning("扫描已取消");
      } else {
        pollTimer = setTimeout(pollTask, 1000);
      }
    } else {
      pollErrorCount.value++;
      if (pollErrorCount.value > 5) {
        loading.value = false;
        lastError.value = "获取任务状态失败";
        lastErrorDetail.value = res.message || "获取任务状态失败";
        ElMessage.error(lastErrorDetail.value);
      } else {
        pollTimer = setTimeout(pollTask, 2000);
      }
    }
  } catch (e) {
    console.error("Poll error:", e);

    if (
      (e.message && e.message.includes("404")) ||
      e.code === 404 ||
      (e.message && e.message.includes("Task not found"))
    ) {
      console.warn("Task not found (404), stopping poll");
      loading.value = false;
      scanTaskId.value = null;
      localStorage.removeItem("vuln_scan_task_id");
      scanStartAt.value = null;
      scanStatus.value = "任务已失效";
      ElMessage.warning("任务不存在或已过期");
      return;
    }
    if (e.message && e.message.includes("message channel closed")) {
      scanStatus.value = "连接不稳定 (浏览器插件干扰?), 正在重试...";
    } else {
      pollErrorCount.value++;
      if (pollErrorCount.value > 5) {
        scanStatus.value = `连接失败 (${pollErrorCount.value}/5), 正在重试...`;
      }
    }

    pollTimer = setTimeout(pollTask, 2000);
  }
};

const handlePauseResume = async () => {
  if (!scanTaskId.value) return;

  try {
    const res = await pauseResumeVulnTask(scanTaskId.value);
    if (res.code === 0) {
      isPaused.value = res.data.status === "paused";
      scanStatus.value = res.data.message;
      ElMessage.success(isPaused.value ? "已暂停" : "已恢复");
    } else {
      ElMessage.error(res.message || "操作失败");
    }
  } catch (e) {
    ElMessage.error("请求失败");
  }
};

const handleCancel = () => {
  if (!scanTaskId.value) return;

  ElMessageBox.confirm("确定要取消当前扫描任务吗？", "提示", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning",
  })
    .then(async () => {
      try {
        const res = await cancelVulnTask(scanTaskId.value);
        if (res.code === 0) {
          ElMessage.success("已请求取消任务");
          scanStatus.value = "正在取消...";
        } else {
          ElMessage.error(res.message || "取消失败");
        }
      } catch (e) {
        console.error("Cancel error:", e);
        if (
          (e.message && e.message.includes("404")) ||
          e.code === 404 ||
          (e.message && e.message.includes("Task not found"))
        ) {
          loading.value = false;
          scanTaskId.value = null;
          localStorage.removeItem("vuln_scan_task_id");
          scanStartAt.value = null;
          scanStatus.value = "任务已失效";
          ElMessage.warning("任务不存在，已清理状态");
        } else {
          ElMessage.error(`取消失败: ${e.message || "请求失败"}`);
        }
      }
    })
    .catch(() => {});
};

onMounted(() => {
  const savedTaskId = localStorage.getItem("vuln_scan_task_id");
  if (savedTaskId) {
    scanTaskId.value = savedTaskId;
    loading.value = true;
    pollTask();
  }
});

onUnmounted(() => {
  stopFpsMonitor();
  if (pollTimer) clearTimeout(pollTimer);
});

watch(
  () => loading.value && !!scanTaskId.value,
  (active) => {
    if (active) {
      startFpsMonitor();
    } else {
      stopFpsMonitor();
    }
  },
  { immediate: true }
);

const getSeverityType = (severity) => {
  const map = {
    critical: "danger",
    high: "danger",
    medium: "warning",
    low: "info",
    info: "info",
  };
  return map[severity.toLowerCase()] || "info";
};
</script>

<style scoped>
.vuln-scan-container {
  padding: 20px;
}
.header {
  margin-bottom: 20px;
}
.scan-form {
  margin-bottom: 20px;
}
.result-area {
  margin-top: 20px;
}
.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
.el-input {
  width: 100%;
}
.template-row {
  display: flex;
  align-items: center;
  width: 100%;
  gap: 12px;
}
.template-input-wrapper {
  flex: 1;
  min-width: 0;
}
.template-input-wrapper :deep(.el-input) {
  max-width: 100%;
}
.template-status-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 16px;
  background-color: var(--el-fill-color-lighter);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
  height: 48px;
  box-sizing: border-box;
}
.template-info {
  display: flex;
  flex-direction: column;
  justify-content: center;
  line-height: 1.2;
}
.info-primary {
  font-size: 13px;
  color: var(--el-text-color-regular);
  display: flex;
  align-items: baseline;
}
.info-primary .count {
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.info-primary .separator {
  margin: 0 4px;
  color: var(--el-text-color-placeholder);
}
.info-secondary {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
  font-size: 12px;
}
.info-secondary .percentage {
  color: var(--el-color-primary);
  font-weight: bold;
}
.scan-metrics {
  margin-top: 8px;
  display: flex;
  justify-content: center;
  gap: 20px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
</style>
