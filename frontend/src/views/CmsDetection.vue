<template>
  <div class="cms-detection">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>CMS识别</span>
        </div>
      </template>

      <el-form :model="form" label-width="120px" @submit.prevent="detectCms">
        <el-form-item label="目标地址">
          <el-input
            v-model="form.target"
            placeholder="请输入目标URL，如：https://example.com"
            :disabled="loading"
          />
        </el-form-item>

        <el-form-item label="检测模式">
          <el-select v-model="form.mode" :disabled="loading">
            <el-option label="基础识别" value="basic" />
            <el-option label="异步识别" value="deep" />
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
            @click="detectCms"
            :loading="loading"
            :disabled="!form.target"
          >
            {{ loading ? "识别中..." : "开始识别" }}
          </el-button>
          <el-button v-if="loading" @click="stopDetection">取消</el-button>
          <el-button
            v-if="detectionResult"
            type="success"
            @click="exportResult"
          >
            导出结果
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="loading" class="progress-card">
      <template #header>
        <div class="card-header">
          <span>识别进度</span>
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

    <!-- 识别结果 -->
    <el-card v-if="detectionResult" class="result-card">
      <template #header>
        <div class="card-header">
          <span>识别结果</span>
          <el-tag
            :type="detectionResult.cms_detected ? 'success' : 'info'"
            size="small"
          >
            {{ detectionResult.cms_detected ? "CMS已识别" : "未识别到CMS" }}
          </el-tag>
        </div>
      </template>

      <div class="result-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="目标地址">
            {{ detectionResult.target }}
          </el-descriptions-item>
          <el-descriptions-item label="最终URL">
            {{ detectionResult.url }}
          </el-descriptions-item>
          <el-descriptions-item label="扫描时间">
            {{ detectionResult.scan_time }}
          </el-descriptions-item>
          <el-descriptions-item label="扫描耗时">
            {{ detectionResult.scan_duration }}
          </el-descriptions-item>
          <el-descriptions-item label="高置信度CMS数量">
            {{ detectionResult.high_confidence_count || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="总CVE数量">
            {{ detectionResult.total_cves || 0 }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- CMS信息 -->
        <div
          v-if="detectionResult.cms_detected && detectionResult.detected_cms"
          class="cms-info"
        >
          <h3>识别到的CMS ({{ detectionResult.detected_cms.length }}个)</h3>
          <div class="cms-details">
            <el-card
              v-for="(cms, index) in detectionResult.detected_cms"
              :key="index"
              class="cms-card"
            >
              <div class="cms-header">
                <h4>{{ cms.name }}</h4>
                <div class="cms-tags">
                  <el-tag type="primary" size="large">
                    {{ cms.version || "版本未知" }}
                  </el-tag>
                  <el-tag
                    :type="getConfidenceType(cms.confidence)"
                    size="small"
                    style="margin-left: 8px"
                  >
                    置信度: {{ cms.confidence }}%
                  </el-tag>
                </div>
              </div>
              <div class="cms-meta">
                <p><strong>类别:</strong> {{ cms.category || "未知" }}</p>
                <p><strong>描述:</strong> {{ cms.description || "无描述" }}</p>
                <p><strong>检测依据:</strong></p>
                <ul v-if="cms.evidence && cms.evidence.length">
                  <li v-for="evidence in cms.evidence" :key="evidence">
                    {{ evidence }}
                  </li>
                </ul>
                <p v-else>无具体检测依据</p>

                <!-- CVE漏洞信息 -->
                <div v-if="cms.cves && cms.cves.length" class="cms-cves">
                  <p>
                    <strong>相关CVE漏洞 ({{ cms.cves.length }}个):</strong>
                  </p>
                  <el-table
                    :data="cms.cves"
                    size="small"
                    style="width: 100%; margin-top: 10px"
                  >
                    <el-table-column
                      prop="cve_id"
                      label="CVE编号"
                      width="150"
                    />
                    <el-table-column
                      prop="severity"
                      label="严重程度"
                      width="120"
                    >
                      <template #default="scope">
                        <el-tag
                          :type="getSeverityType(scope.row.severity)"
                          size="small"
                        >
                          {{ scope.row.severity }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column
                      prop="score"
                      label="CVSS评分"
                      width="100"
                    />
                    <el-table-column prop="description" label="描述" />
                    <el-table-column
                      prop="published_date"
                      label="发布日期"
                      width="120"
                    />
                  </el-table>
                </div>
              </div>
            </el-card>
          </div>
        </div>

        <!-- 未检测到CMS时的建议 -->
        <div
          v-if="!detectionResult.cms_detected && detectionResult.suggestions"
          class="suggestions"
        >
          <h3>检测建议</h3>
          <el-alert
            v-for="(suggestion, index) in detectionResult.suggestions"
            :key="index"
            :title="suggestion"
            type="info"
            :closable="false"
            style="margin-bottom: 8px"
          />
        </div>

        <!-- 检测详情 -->
        <div class="detection-details">
          <h3>检测详情</h3>
          <el-collapse v-model="activeCollapse">
            <el-collapse-item title="服务器响应信息" name="response">
              <el-descriptions :column="2" size="small" border>
                <el-descriptions-item label="状态码">
                  <el-tag
                    :type="
                      getStatusType(detectionResult.response_info?.status_code)
                    "
                    size="small"
                  >
                    {{ detectionResult.response_info?.status_code || "未知" }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="服务器">
                  {{ detectionResult.response_info?.server || "未知" }}
                </el-descriptions-item>
                <el-descriptions-item label="内容类型">
                  {{ detectionResult.response_info?.content_type || "未知" }}
                </el-descriptions-item>
                <el-descriptions-item label="内容长度">
                  {{
                    formatBytes(detectionResult.response_info?.content_length)
                  }}
                </el-descriptions-item>
              </el-descriptions>
            </el-collapse-item>

            <el-collapse-item title="检测统计" name="stats">
              <el-descriptions :column="2" size="small" border>
                <el-descriptions-item label="检测到的CMS数量">
                  {{ detectionResult.detected_cms?.length || 0 }}
                </el-descriptions-item>
                <el-descriptions-item label="高置信度CMS">
                  {{ detectionResult.high_confidence_count || 0 }}
                </el-descriptions-item>
                <el-descriptions-item label="总CVE数量">
                  {{ detectionResult.total_cves || 0 }}
                </el-descriptions-item>
                <el-descriptions-item label="扫描耗时">
                  {{ detectionResult.scan_duration }}
                </el-descriptions-item>
              </el-descriptions>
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
import { useOpsStore } from "@/stores/ops";

export default {
  name: "CmsDetection",
  setup() {
    const opsStore = useOpsStore();
    return { opsStore };
  },
  data() {
    return {
      form: { target: "", timeout: 30, mode: "basic" },
      errorMessage: "",
      activeCollapse: ["response", "stats"],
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
      console.log("[CMS Detection] Raw result:", raw);
      console.log("[CMS Detection] Current op status:", this.currentOp?.status);

      if (!raw) {
        console.log("[CMS Detection] No raw result");
        return null;
      }
      console.log("[CMS Detection] Returning result:", raw);
      return raw;
    },
    errorMessageToShow() {
      return this.errorMessage || this.currentOp?.error || "";
    },
  },
  methods: {
    async detectCms() {
      if (!this.form.target) {
        this.errorMessage = "请输入目标地址";
        return;
      }
      const target = this.form.target.trim();
      if (!target) {
        this.errorMessage = "请输入目标地址";
        return;
      }
      let normalizedTarget = target;
      try {
        if (/^https?:\/\//i.test(target)) {
          normalizedTarget = new URL(target).toString();
        } else if (target.startsWith("//")) {
          normalizedTarget = new URL(`http:${target}`).toString();
        } else {
          normalizedTarget = new URL(`http://${target}`).toString();
        }
      } catch (_) {
        this.errorMessage =
          "请输入有效的目标地址（支持完整网址）。例如：\n• https://example.com/\n• http://example.com/path\n• example.com\n• example.com/path\n• 192.168.1.1:8080\n• localhost:3000";
        this.$message.error("目标地址格式不正确");
        return;
      }
      this.errorMessage = "";
      const id = await this.opsStore.startCmsDetection(normalizedTarget, {
        timeout: this.form.timeout,
        mode: this.form.mode,
      });
      this.currentOpId = id;
    },
    stopDetection() {
      if (this.currentOpId) this.opsStore.cancelOp(this.currentOpId);
      this.$message.info("识别已取消");
    },
    getConfidenceType(confidence) {
      if (confidence >= 80) return "success";
      if (confidence >= 60) return "warning";
      if (confidence >= 40) return "info";
      return "danger";
    },
    getStatusType(statusCode) {
      if (!statusCode) return "info";
      if (statusCode >= 200 && statusCode < 300) return "success";
      if (statusCode >= 300 && statusCode < 400) return "warning";
      if (statusCode >= 400) return "danger";
      return "info";
    },
    formatBytes(bytes) {
      if (!bytes || bytes === 0) return "0 B";
      const k = 1024;
      const sizes = ["B", "KB", "MB", "GB"];
      const i = Math.floor(Math.log(bytes) / Math.log(k));
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
    },
    formatHeaders(headers) {
      if (!headers) return [];
      return Object.entries(headers).map(([name, value]) => ({
        name,
        value: Array.isArray(value) ? value.join(", ") : value,
      }));
    },
    getSeverityType(severity) {
      const severityMap = {
        CRITICAL: "danger",
        HIGH: "danger",
        MEDIUM: "warning",
        LOW: "info",
      };
      return severityMap[severity?.toUpperCase()] || "info";
    },
    exportResult() {
      if (!this.detectionResult) return;
      const dataStr = JSON.stringify(this.detectionResult, null, 2);
      const dataBlob = new Blob([dataStr], { type: "application/json" });
      const url = URL.createObjectURL(dataBlob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `cms-detection-${this.detectionResult.target.replace(
        /[^a-zA-Z0-9]/g,
        "_"
      )}-${Date.now()}.json`;
      link.click();
      URL.revokeObjectURL(url);
      this.$message({
        message: "检测结果已导出",
        type: "success",
        duration: 2000,
      });
    },
    clearError() {
      this.errorMessage = "";
    },
  },
  mounted() {
    const latest = this.opsStore.opsByType("cmsDetection")[0];
    if (latest) this.currentOpId = latest.id;
  },
};
</script>

<style scoped>
/* 简约大气的整体布局 */
.cms-detection {
  padding: 0;
  min-height: 100%;
  display: block;
}

/* 卡片样式 - 去除多余装饰 */
.cms-detection :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid #e4e7ed;
  margin-bottom: 0;
  display: block;
}

.cms-detection :deep(.el-card__header) {
  padding: 16px 24px;
  border-bottom: 1px solid var(--card-border);
  background: var(--card-header-bg);
}

.cms-detection :deep(.el-card__body) {
  padding: 24px;
  display: block;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
  color: var(--text-primary);
  font-size: 14px;
}

.result-card {
  margin-top: 0;
  border-top: 1px solid var(--card-border);
}

.result-content {
  margin-top: 16px;
  overflow: visible;
}

.cms-info {
  margin: 16px 0;
}

.cms-info h3 {
  color: var(--text-primary);
  margin-bottom: 12px;
  font-size: 14px;
  font-weight: 500;
  border-bottom: 1px solid var(--card-border);
  padding-bottom: 6px;
}

.cms-details {
  margin-top: 12px;
}

.cms-card {
  margin-bottom: 12px;
  border: 1px solid var(--card-border);
  border-radius: 0;
}

.cms-card:hover {
  background-color: var(--hover-bg);
}

.cms-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--card-border);
}

.cms-header h4 {
  margin: 0;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
}

.cms-tags {
  display: flex;
  align-items: center;
  gap: 6px;
}

.cms-meta {
  line-height: 1.5;
}

.cms-meta p {
  margin: 6px 0;
  color: var(--text-secondary, #606266);
  font-size: 13px;
}

.cms-meta strong {
  color: var(--text-primary);
}

.cms-meta ul {
  margin: 6px 0;
  padding-left: 16px;
  color: var(--text-secondary, #606266);
  font-size: 13px;
}

.cms-meta li {
  margin: 3px 0;
  padding: 1px 0;
}

.cms-cves {
  margin-top: 12px;
  padding: 12px;
  background-color: var(--card-header-bg);
  border-radius: 0;
  border-left: 3px solid #e6a23c;
}

.suggestions {
  margin: 16px 0;
}

.suggestions h3 {
  color: var(--text-primary);
  margin-bottom: 12px;
  font-size: 14px;
  font-weight: 500;
}

.detection-details {
  margin-top: 20px;
}

.detection-details h3 {
  margin-bottom: 12px;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
  border-bottom: 1px solid var(--card-border);
  padding-bottom: 6px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .cms-detection :deep(.el-card__header) {
    padding: 12px 16px;
  }

  .cms-detection :deep(.el-card__body) {
    padding: 16px;
  }

  .cms-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .cms-tags {
    width: 100%;
    justify-content: flex-start;
  }
}

/* 表格样式 */
.cms-detection :deep(.el-table) {
  border-radius: 0;
  font-size: 13px;
}

.cms-detection :deep(.el-table th) {
  background-color: var(--table-header-bg);
  color: var(--text-primary);
  font-weight: 500;
  font-size: 13px;
}

.cms-detection :deep(.el-table td) {
  font-size: 13px;
}

/* 描述列表样式 */
.cms-detection :deep(.el-descriptions__label) {
  font-weight: 500;
  color: var(--text-primary);
  font-size: 13px;
}

.cms-detection :deep(.el-descriptions__content) {
  font-size: 13px;
}

/* 折叠面板样式 */
.cms-detection :deep(.el-collapse-item__header) {
  font-weight: 500;
  color: var(--text-primary);
  font-size: 13px;
}
</style>
