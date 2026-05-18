<template>
  <div class="waf-detection">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>WAF识别</span>
        </div>
      </template>

      <el-form :model="form" label-width="120px" @submit.prevent="detectWaf">
        <el-form-item label="目标地址">
          <el-input
            v-model="form.target"
            placeholder="请输入目标URL或IP地址，如：example.com 或 192.168.1.1"
            :disabled="loading"
          />
        </el-form-item>

        <el-form-item label="检测模式">
          <el-select v-model="form.mode" :disabled="loading">
            <el-option label="基础检测" value="basic" />
            <el-option label="深度检测" value="deep" />
          </el-select>
        </el-form-item>

        <el-form-item label="超时时间">
          <el-select v-model="form.timeout" :disabled="loading">
            <el-option label="10秒" :value="10" />
            <el-option label="30秒" :value="30" />
            <el-option label="60秒" :value="60" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            @click="detectWaf"
            :loading="loading"
            :disabled="!form.target"
          >
            {{ loading ? "检测中..." : "开始检测" }}
          </el-button>
          <el-button v-if="loading" @click="stopDetection">
            停止检测
          </el-button>
          <el-button
            v-if="detectionResult"
            type="success"
            @click="exportReport('json')"
          >
            导出JSON
          </el-button>
          <el-button
            v-if="detectionResult"
            type="warning"
            @click="exportReport('markdown')"
          >
            导出Markdown
          </el-button>
          <el-button v-if="detectionResult" @click="copyEvidence">
            复制证据
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 检测进度 -->
    <el-card v-if="loading" class="progress-card">
      <template #header>
        <div class="card-header">
          <span>检测进度</span>
        </div>
      </template>
      <div class="progress-content">
        <div class="progress-label">
          <span>当前进度</span>
          <span>{{ processed }} / {{ total }} 步（{{ progressToShow }}%）</span>
        </div>
        <el-progress :percentage="progressToShow" :stroke-width="16" />
      </div>
    </el-card>

    <!-- 检测结果 -->
    <el-card v-if="detectionResult" class="result-card">
      <template #header>
        <div class="card-header">
          <span>检测结果</span>
          <el-tag
            :type="detectionResult.waf_detected ? 'danger' : 'success'"
            size="small"
          >
            {{ detectionResult.waf_detected ? "WAF已检测到" : "未检测到WAF" }}
          </el-tag>
        </div>
      </template>

      <div class="result-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="目标地址">
            {{ detectionResult.target }}
          </el-descriptions-item>
          <el-descriptions-item label="检测模式">
            {{
              (detectionResult.scan_type || detectionResult.mode) === "basic"
                ? "基础检测"
                : "深度检测"
            }}
          </el-descriptions-item>
          <el-descriptions-item label="检测时间">
            {{ new Date(detectionResult.timestamp).toLocaleString() }}
          </el-descriptions-item>
          <el-descriptions-item label="扫描耗时">
            {{
              detectionResult.scan_time ||
              (detectionResult.response_time != null
                ? detectionResult.response_time + "ms"
                : "-")
            }}
          </el-descriptions-item>
          <el-descriptions-item label="最终分数">
            {{
              detectionResult.final_score != null
                ? detectionResult.final_score
                : "-"
            }}
          </el-descriptions-item>
          <el-descriptions-item label="判定阈值">
            {{
              detectionResult.threshold != null
                ? detectionResult.threshold
                : "-"
            }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- WAF信息 -->
        <div v-if="detectionResult.waf_detected" class="waf-info">
          <h3>检测到的WAF</h3>
          <div class="waf-list">
            <el-tag
              v-for="waf in detectionResult.detected_wafs"
              :key="waf.name"
              type="danger"
              size="large"
              class="waf-tag"
            >
              {{ waf.name }}
              <el-tooltip :content="waf.confidence + '% 置信度'">
                <el-badge
                  :value="waf.confidence + '%'"
                  class="confidence-badge"
                />
              </el-tooltip>
            </el-tag>
          </div>
        </div>

        <!-- 检测详情 -->
        <div class="detection-details">
          <h3>检测详情</h3>
          <el-collapse v-model="activeCollapse">
            <el-collapse-item title="HTTP响应头" name="headers">
              <el-table
                :data="formatHeaders(detectionResult.headers)"
                size="small"
              >
                <el-table-column prop="name" label="Header名称" width="200" />
                <el-table-column prop="value" label="值" />
              </el-table>
            </el-collapse-item>

            <el-collapse-item
              v-if="
                detectionResult.detected_wafs &&
                detectionResult.detected_wafs.length
              "
              title="证据明细"
              name="evidence"
            >
              <el-table
                :data="flattenEvidence(detectionResult.detected_wafs)"
                size="small"
              >
                <el-table-column prop="name" label="WAF名称" width="200" />
                <el-table-column prop="reason" label="证据" />
                <el-table-column prop="confidence" label="置信度" width="120" />
              </el-table>
            </el-collapse-item>

            <el-collapse-item title="服务器信息" name="server">
              <el-descriptions :column="1" size="small">
                <el-descriptions-item label="服务器">
                  {{ detectionResult.server || "未知" }}
                </el-descriptions-item>
                <el-descriptions-item label="状态码">
                  {{ detectionResult.status_code }}
                </el-descriptions-item>
                <el-descriptions-item label="内容类型">
                  {{ detectionResult.content_type || "未知" }}
                </el-descriptions-item>
              </el-descriptions>
            </el-collapse-item>

            <el-collapse-item
              v-if="detectionResult.payload_results"
              title="Payload测试结果"
              name="payloads"
            >
              <el-table :data="detectionResult.payload_results" size="small">
                <el-table-column
                  prop="payload"
                  label="测试Payload"
                  width="300"
                />
                <el-table-column
                  prop="technique"
                  label="绕过技术"
                  width="160"
                />
                <el-table-column prop="encoded" label="编码值" />
                <el-table-column
                  prop="status_code"
                  label="状态码"
                  width="100"
                />
                <el-table-column prop="blocked" label="是否被拦截" width="120">
                  <template #default="scope">
                    <el-tag
                      :type="scope.row.blocked ? 'danger' : 'success'"
                      size="small"
                    >
                      {{ scope.row.blocked ? "已拦截" : "未拦截" }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="response_time"
                  label="响应时间"
                  width="100"
                />
              </el-table>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
    </el-card>

    <!-- 错误信息 -->
    <el-alert
      v-if="errorMessageToShow"
      :title="errorMessageToShow"
      type="error"
      show-icon
      closable
      @close="clearError"
    />
  </div>
</template>

<script>
import { exportWafReport } from "@/services/collector";
import { useOpsStore } from "@/stores/ops";

export default {
  name: "WafDetection",
  setup() {
    const opsStore = useOpsStore();
    return { opsStore };
  },
  data() {
    return {
      form: { target: "", mode: "basic", timeout: 30 },
      errorMessage: "",
      activeCollapse: ["headers", "evidence"],
      currentOpId: null,
    };
  },
  computed: {
    currentOp() {
      return this.currentOpId ? this.opsStore.getOp(this.currentOpId) : null;
    },
    loading() {
      return this.currentOp && this.currentOp.status === "running";
    },
    processed() {
      return this.currentOp?.processed || 0;
    },
    total() {
      return this.currentOp?.total || 0;
    },
    progressToShow() {
      const p = Number(this.currentOp?.progress || 0);
      if (!Number.isNaN(p) && p > 0) {
        if (
          this.loading &&
          p >= 100 &&
          this.total > 0 &&
          this.processed < this.total
        ) {
          return Math.min(100, Math.round((this.processed / this.total) * 100));
        }
        return Math.min(100, Math.round(p));
      }
      if (this.total > 0) {
        return Math.min(100, Math.round((this.processed / this.total) * 100));
      }
      return 0;
    },
    detectionResult() {
      const raw = this.currentOp?.result;
      if (!raw) return null;
      const data = raw && raw.data ? raw.data : raw;
      const detectedWafs = data.detected_wafs || data.wafs || [];
      const wafDetected =
        data.waf_detected !== undefined
          ? data.waf_detected
          : detectedWafs.length > 0;
      return {
        ...data,
        timestamp: data.timestamp || Date.now(),
        scan_time: data.scan_time || null,
        response_time:
          typeof data.response_time === "number" ? data.response_time : null,
        final_score:
          typeof data.final_score === "number"
            ? data.final_score
            : Array.isArray(detectedWafs)
            ? Math.max(...detectedWafs.map((w) => w.confidence || 0), 0)
            : null,
        threshold: typeof data.threshold === "number" ? data.threshold : null,
        detected_wafs: detectedWafs,
        waf_detected: wafDetected,
        headers: data.headers || {},
        server: data.server || "",
        status_code: data.status_code || "",
        content_type: data.content_type || "",
      };
    },
    errorMessageToShow() {
      return this.errorMessage || this.currentOp?.error || "";
    },
  },
  methods: {
    async detectWaf() {
      if (!this.form.target) {
        this.$message.warning("请输入目标地址");
        return;
      }
      this.errorMessage = "";
      const id = await this.opsStore.startWafDetection(this.form.target, {
        timeout: this.form.timeout,
        mode: this.form.mode,
      });
      this.currentOpId = id;
    },
    stopDetection() {
      if (this.currentOpId) this.opsStore.cancelOp(this.currentOpId);
      this.$message.info("检测已停止");
    },
    formatHeaders(headers) {
      if (!headers) return [];
      return Object.entries(headers).map(([name, value]) => ({
        name,
        value: Array.isArray(value) ? value.join(", ") : value,
      }));
    },
    flattenEvidence(wafs) {
      const rows = [];
      (wafs || []).forEach((waf) => {
        (waf.reasons || []).forEach((r) => {
          rows.push({ name: waf.name, reason: r, confidence: waf.confidence });
        });
      });
      return rows;
    },
    async exportReport(format) {
      try {
        const content = await exportWafReport(this.form.target, {
          format,
          timeout: this.form.timeout,
        });
        if (format === "markdown") {
          const blob = new Blob([content], {
            type: "text/markdown;charset=utf-8",
          });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `waf-report-${Date.now()}.md`;
          a.click();
          URL.revokeObjectURL(url);
        } else {
          const data =
            typeof content === "string" ? JSON.parse(content) : content;
          const blob = new Blob([JSON.stringify(data, null, 2)], {
            type: "application/json",
          });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `waf-report-${Date.now()}.json`;
          a.click();
          URL.revokeObjectURL(url);
        }
        this.$message.success("报告导出成功");
      } catch (e) {
        this.$message.error(e.message || "报告导出失败");
      }
    },
    async copyEvidence() {
      const evidences = this.flattenEvidence(
        this.detectionResult?.detected_wafs || []
      );
      const text = evidences
        .map((e) => `${e.name}: ${e.reason} (置信度 ${e.confidence})`)
        .join("\n");
      try {
        await navigator.clipboard.writeText(text);
        this.$message.success("证据已复制到剪贴板");
      } catch (e) {
        this.$message.error("复制失败，请手动选择文本复制");
      }
    },
    clearError() {
      this.errorMessage = "";
    },
  },
  mounted() {
    const latest = this.opsStore.opsByType("wafDetection")[0];
    if (latest) this.currentOpId = latest.id;
  },
};
</script>

<style scoped>
.waf-detection {
  padding: 0;
  margin: 0;
}

.box-card {
  margin-bottom: 16px;
}

.box-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.box-card :deep(.el-card__header) {
  padding: 16px;
  border-bottom: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
}

.box-card :deep(.el-card__body) {
  padding: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-card {
  margin-top: 16px;
}

.result-card :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: 1px solid var(--card-border);
}

.result-card :deep(.el-card__header) {
  padding: 16px;
  border-bottom: 1px solid var(--card-border);
  background-color: var(--card-header-bg);
}

.result-card :deep(.el-card__body) {
  padding: 16px;
}

.result-content {
  margin-top: 16px;
}

.waf-info {
  margin: 16px 0;
}

.waf-info h3 {
  margin-bottom: 12px;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
}

.waf-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.waf-tag {
  position: relative;
  padding: 6px 12px;
  font-size: 13px;
}

.confidence-badge {
  margin-left: 6px;
}

.detection-details {
  margin-top: 24px;
}

.detection-details h3 {
  margin-bottom: 12px;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
}

.el-collapse {
  border: none;
}

.el-table {
  margin-top: 10px;
}

.detection-details :deep(.el-collapse-item__content) {
  max-height: 320px;
  overflow: auto;
}

.detection-details :deep(.el-table .cell) {
  white-space: normal;
  word-break: break-word;
}
</style>
