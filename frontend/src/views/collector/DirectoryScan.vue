<template>
  <div class="directory-scan">
    <div class="page-header">
      <h1>目录扫描</h1>
      <p>扫描网站目录结构，发现隐藏的文件和目录</p>
    </div>

    <el-card class="input-card">
      <template #header>
        <div class="card-header">
          <span>目录扫描配置</span>
        </div>
      </template>

      <el-form :inline="true" @submit.prevent>
        <el-form-item label="目标URL">
          <el-input
            v-model="targetUrl"
            placeholder="https://example.com"
            clearable
            style="width: 300px"
          />
        </el-form-item>
        <el-form-item label="执行模式">
          <el-select v-model="mode" placeholder="同步" style="width: 120px">
            <el-option label="同步" value="basic" />
            <el-option label="异步" value="async" />
          </el-select>
        </el-form-item>
        <el-form-item label="技术栈">
          <el-select
            v-model="techStackFilter"
            placeholder="自动检测"
            style="width: 120px"
          >
            <el-option label="自动检测" value="" />
            <el-option label="PHP" value="php" />
            <el-option label="ASP" value="asp" />
            <el-option label="Java" value="java" />
            <el-option label="Python" value="python" />
            <el-option label="Node.js" value="nodejs" />
            <el-option label="通用" value="common" />
          </el-select>
        </el-form-item>
        <el-form-item label="超时(秒)">
          <el-input-number v-model="timeout" :min="1" :max="30" />
        </el-form-item>
        <el-form-item label="并发数">
          <el-input-number v-model="threads" :min="1" :max="50" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="startScan">
            {{ loading ? "扫描中..." : "开始扫描" }}
          </el-button>
          <el-button v-if="loading" @click="cancelScan">取消</el-button>
        </el-form-item>
      </el-form>

      <el-form :inline="true" style="margin-top: 16px">
        <el-form-item label="状态码过滤">
          <el-select
            v-model="statusFilter"
            multiple
            placeholder="选择要显示的状态码"
            style="width: 300px"
          >
            <el-option label="200 (成功)" value="200" />
            <el-option label="403 (禁止访问)" value="403" />
            <el-option label="401 (未授权)" value="401" />
            <el-option label="301/302 (重定向)" value="redirect" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button-group>
            <el-button size="small" @click="setQuickFilter('success')"
              >成功路径</el-button
            >
            <el-button size="small" @click="setQuickFilter('accessible')"
              >可访问</el-button
            >
            <el-button size="small" @click="setQuickFilter('all')"
              >全部结果</el-button
            >
          </el-button-group>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 扫描进度 -->
    <div v-if="loading || scanResults.length > 0" class="progress-section">
      <div v-if="loading">
        <el-card class="progress-card">
          <template #header>
            <div class="card-header">
              <span>扫描进度</span>
            </div>
          </template>
          <div class="status-info">
            <el-text type="primary">{{ scanStatus }}</el-text>
          </div>
          <el-progress
            :percentage="progressPercentage"
            :status="loading ? 'success' : 'success'"
            :stroke-width="8"
            class="progress-bar"
          />
          <div class="progress-details">
            <el-text size="small" type="info">
              已扫描: {{ processed }} / {{ total }} ({{
                progressPercentage.toFixed(1)
              }}%)
            </el-text>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 扫描结果摘要 -->
    <div v-if="scanResults.length > 0" class="results-summary">
      <el-row :gutter="16">
        <el-col :span="24">
          <el-card class="summary-card">
            <template #header>
              <div class="card-header">
                <span>扫描结果摘要</span>
                <el-button size="small" @click="exportResults"
                  >导出结果</el-button
                >
              </div>
            </template>

            <el-row :gutter="16" class="summary-stats">
              <el-col :span="4">
                <div class="stat-item">
                  <div class="stat-value">
                    {{ detectedTechStack || "未检测到" }}
                  </div>
                  <div class="stat-label">检测到的技术栈</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="stat-item">
                  <div class="stat-value">{{ scanResults.length }}</div>
                  <div class="stat-label">总扫描路径</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="stat-item">
                  <div class="stat-value">{{ existingPaths.length }}</div>
                  <div class="stat-label">存在的路径</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="stat-item">
                  <div class="stat-value">{{ accessiblePaths.length }}</div>
                  <div class="stat-label">可访问路径</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="stat-item">
                  <div class="stat-value">{{ scanDuration }}秒</div>
                  <div class="stat-label">扫描耗时</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="stat-item">
                  <div class="stat-value">
                    {{ Object.keys(statusCodeDistribution).length }}
                  </div>
                  <div class="stat-label">状态码类型</div>
                </div>
              </el-col>
            </el-row>

            <!-- 状态码分布 -->
            <div class="status-distribution">
              <h4>状态码分布</h4>
              <div class="status-items">
                <el-tag
                  v-for="(count, status) in statusCodeDistribution"
                  :key="status"
                  :type="getStatusTagType(status)"
                  class="status-tag"
                >
                  {{ status }}: {{ count }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 详细结果 -->
    <div v-if="filteredResults.length > 0" class="results-table">
      <el-row :gutter="16">
        <el-col :span="24">
          <el-card class="result-card">
            <template #header>
              <div class="card-header">
                <span>详细扫描结果 ({{ filteredResults.length }} 条)</span>
                <div class="header-actions">
                  <el-button size="small" @click="exportResults"
                    >导出结果</el-button
                  >
                </div>
              </div>
            </template>

            <!-- 结果表格 -->
            <el-table
              :data="paginatedResults"
              stripe
              style="width: 100%"
              max-height="600"
              :default-sort="{ prop: 'status_code', order: 'ascending' }"
            >
              <el-table-column prop="url" label="路径" min-width="300">
                <template #default="{ row }">
                  <el-link
                    :href="row.url || targetUrl.replace(/\/$/, '') + row.path"
                    target="_blank"
                    rel="noopener noreferrer"
                    :type="row.accessible ? 'primary' : 'info'"
                    :disabled="!row.accessible"
                  >
                    <code>{{
                      row.url || targetUrl.replace(/\/$/, "") + row.path
                    }}</code>
                  </el-link>
                </template>
              </el-table-column>

              <el-table-column
                prop="status_code"
                label="状态码"
                width="100"
                sortable
              >
                <template #default="{ row }">
                  <el-tag
                    :type="getStatusTagType(row.status_code)"
                    size="small"
                  >
                    {{ row.status_code }}
                  </el-tag>
                </template>
              </el-table-column>

              <el-table-column
                prop="content_length"
                label="大小"
                width="120"
                sortable
              >
                <template #default="{ row }">
                  {{ formatSize(row.content_length) }}
                </template>
              </el-table-column>

              <el-table-column prop="content_type" label="类型" width="150">
                <template #default="{ row }">
                  <el-text size="small" type="info">
                    {{ getContentType(row.content_type) }}
                  </el-text>
                </template>
              </el-table-column>

              <el-table-column label="操作" width="100" align="center">
                <template #default="{ row }">
                  <el-button
                    v-if="row.accessible"
                    size="small"
                    type="primary"
                    link
                    @click="
                      openUrl(
                        row.url || targetUrl.replace(/\/$/, '') + row.path
                      )
                    "
                  >
                    访问
                  </el-button>
                  <el-text v-else size="small" type="info">不可访问</el-text>
                </template>
              </el-table-column>
            </el-table>

            <!-- 分页 -->
            <div v-if="totalPages > 1" class="pagination-wrapper">
              <el-pagination
                v-model:current-page="currentPage"
                :page-size="pageSize"
                :total="filteredResults.length"
                layout="prev, pager, next, jumper, total"
                small
              />
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 错误信息 -->
    <div v-if="errorMessage" class="error-message">
      <h3>扫描失败</h3>
      <p>{{ errorMessage }}</p>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from "vue";
import { directoryService } from "@/services/api";
import { useOpsStore } from "@/stores/ops";

export default {
  name: "DirectoryScan",
  setup() {
    const opsStore = useOpsStore();
    // 响应式数据
    const targetUrl = ref("");
    const mode = ref("basic");
    const techStackFilter = ref("");
    const timeout = ref(30);
    const threads = ref(10);
    const statusFilter = ref([]);
    const currentOpId = ref(null);
    const currentOp = computed(() =>
      currentOpId.value ? opsStore.getOp(currentOpId.value) : null
    );
    const loading = computed(
      () => currentOp.value && currentOp.value.status === "running"
    );
    const scanResult = computed(() => {
      const raw = currentOp.value?.result;
      if (!raw) return null;
      return raw && raw.data ? raw.data : raw;
    });
    const errorMessage = ref("");
    const processed = computed(() => currentOp.value?.processed || 0);
    const total = computed(() => currentOp.value?.total || 0);
    const progressPercent = computed(() =>
      Number(currentOp.value?.progress || 0)
    );
    const currentPage = ref(1);
    const pageSize = ref(50);
    const scanResults = computed(() => scanResult.value?.results?.all || []);
    const existingPaths = computed(
      () => scanResult.value?.results?.existing || []
    );
    const accessiblePaths = computed(
      () => scanResult.value?.results?.accessible || []
    );
    const detectedTechStack = computed(
      () =>
        scanResult.value?.detected_tech_stacks?.join(", ") ||
        scanResult.value?.tech_stack ||
        ""
    );
    const scanDuration = computed(
      () =>
        scanResult.value?.scan_info?.scan_duration ??
        scanResult.value?.duration ??
        0
    );
    const statusCodeDistribution = computed(
      () =>
        scanResult.value?.status_summary ||
        scanResult.value?.status_distribution ||
        {}
    );
    const scanStatus = computed(() => {
      const s = currentOp.value?.status;
      if (s === "running")
        return `扫描进行中... ${Math.round(progressPercent.value)}%`;
      if (s === "completed") return "扫描完成";
      if (s === "failed") return "扫描失败";
      if (s === "canceled") return "已取消";
      return "准备扫描";
    });
    const progressPercentage = computed(() => progressPercent.value || 0);

    // 计算属性
    const filteredResults = computed(() => {
      if (!scanResult.value) return [];

      let results = scanResult.value.results.all || [];

      const sel = statusFilter.value;
      if (Array.isArray(sel) && sel.length > 0) {
        const codes = new Set();
        sel.forEach((v) => {
          if (v === "redirect") {
            codes.add(301);
            codes.add(302);
          } else {
            const n = parseInt(v);
            if (!Number.isNaN(n)) codes.add(n);
          }
        });
        if (codes.size > 0) {
          results = results.filter((r) => codes.has(r.status_code));
        }
      }

      return results.sort((a, b) => {
        if (a.accessible && !b.accessible) return -1;
        if (!a.accessible && b.accessible) return 1;
        return a.status_code - b.status_code;
      });
    });

    const totalPages = computed(() => {
      return Math.ceil(filteredResults.value.length / pageSize.value);
    });

    const paginatedResults = computed(() => {
      const start = (currentPage.value - 1) * pageSize.value;
      const end = start + pageSize.value;
      return filteredResults.value.slice(start, end);
    });

    // 监听状态过滤器变化，重置页码
    watch(statusFilter, () => {
      currentPage.value = 1;
    });

    // 方法
    const startScan = async () => {
      if (!targetUrl.value) {
        alert("请输入目标URL");
        return;
      }
      errorMessage.value = "";
      try {
        const params = {
          timeout: timeout.value,
          threads: threads.value,
          mode: mode.value,
        };
        if (techStackFilter.value) params.tech_stack = techStackFilter.value;
        const id = await opsStore.startDirectoryScan(targetUrl.value, params);
        currentOpId.value = id;
      } catch (error) {
        console.error("目录扫描失败:", error);
        errorMessage.value = error.message || "网络请求失败";
      }
    };

    const cancelScan = () => {
      if (currentOpId.value) opsStore.cancelOp(currentOpId.value);
    };

    const clearResults = () => {
      scanResult.value = null;
      errorMessage.value = "";
      currentPage.value = 1;
    };

    const exportResults = () => {
      if (!scanResult.value) return;

      const data = filteredResults.value.map((result) => ({
        路径: result.path,
        完整URL: result.url,
        状态码: result.status_code,
        大小: result.content_length,
        类型: result.content_type,
        是否存在: result.exists ? "是" : "否",
        是否可访问: result.accessible ? "是" : "否",
      }));

      const csv = [
        Object.keys(data[0]).join(","),
        ...data.map((row) => Object.values(row).join(",")),
      ].join("\n");

      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `directory_scan_${new Date().getTime()}.csv`;
      link.click();
    };

    const openUrl = (url) => {
      window.open(url, "_blank", "noopener,noreferrer");
    };

    const getStatusClass = (status) => {
      const code = parseInt(status);
      if (code === 200) return "status-success";
      if (code === 403 || code === 401) return "status-forbidden";
      if (code === 301 || code === 302) return "status-redirect";
      if (code === 404) return "status-notfound";
      if (code >= 500) return "status-error";
      return "status-other";
    };

    const getStatusName = (status) => {
      const code = parseInt(status);
      const names = {
        200: "成功",
        301: "永久重定向",
        302: "临时重定向",
        401: "需要认证",
        403: "禁止访问",
        404: "未找到",
        500: "服务器错误",
        0: "无响应",
      };
      return names[code] || "其他";
    };

    const getRowClass = (result) => {
      if (result.accessible) return "row-accessible";
      if (result.exists) return "row-exists";
      return "row-notfound";
    };

    const formatSize = (bytes) => {
      if (!bytes || bytes === 0) return "-";
      if (bytes < 1024) return bytes + " B";
      if (bytes < 1024 * 1024) return Math.round(bytes / 1024) + " KB";
      return Math.round(bytes / (1024 * 1024)) + " MB";
    };

    const getContentType = (contentType) => {
      if (!contentType) return "-";
      if (contentType.includes("text/html")) return "HTML";
      if (contentType.includes("application/json")) return "JSON";
      if (contentType.includes("text/css")) return "CSS";
      if (contentType.includes("application/javascript")) return "JS";
      if (contentType.includes("image/")) return "图片";
      return contentType.split(";")[0];
    };

    onMounted(() => {
      const latest = opsStore.opsByType("directoryScan")[0];
      if (latest) currentOpId.value = latest.id;
    });

    return {
      targetUrl,
      mode,
      techStackFilter,
      timeout,
      threads,
      statusFilter,
      loading,
      scanResult,
      errorMessage,
      processed,
      total,
      progressPercent,
      currentPage,
      pageSize,
      filteredResults,
      totalPages,
      paginatedResults,
      startScan,
      cancelScan,
      clearResults,
      exportResults,
      openUrl,
      getStatusClass,
      getStatusName,
      getRowClass,
      formatSize,
      getContentType,
      scanResults,
      existingPaths,
      accessiblePaths,
      detectedTechStack,
      scanDuration,
      statusCodeDistribution,
      scanStatus,
      progressPercentage,
      setQuickFilter: (type) => {
        if (type === "success") {
          statusFilter.value = ["200"];
        } else if (type === "accessible") {
          statusFilter.value = ["200", "403", "401", "redirect"];
        } else {
          statusFilter.value = [];
        }
      },
      getStatusTagType: (status) => {
        const code = parseInt(status);
        if (code === 200) return "success";
        if (code === 403 || code === 401) return "warning";
        if (code === 301 || code === 302) return "info";
        if (code === 404) return "info";
        if (code >= 500) return "danger";
        return "";
      },
    };
  },
};
</script>

<style scoped>
/* 简约大气的整体布局 */
.directory-scan {
  padding: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 页面头部 - 紧凑设计 */
.page-header {
  background: var(--card-bg);
  border-bottom: 1px solid var(--card-border);
  padding: 16px 24px;
  margin-bottom: 0;
}

.page-header h1 {
  font-size: 20px;
  font-weight: 500;
  color: var(--text-primary);
  margin: 0 0 4px 0;
}

.page-header p {
  font-size: 14px;
  color: var(--text-secondary);
  margin: 0;
}

/* 卡片样式 - 去除多余装饰 */
.directory-scan :deep(.el-card) {
  border-radius: 0;
  box-shadow: none;
  border: none;
  border-bottom: 1px solid var(--card-border);
  margin-bottom: 0;
}

.directory-scan :deep(.el-card__header) {
  padding: 16px 24px;
  border-bottom: 1px solid var(--card-border);
  background: var(--card-header-bg);
}

.directory-scan :deep(.el-card__body) {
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

/* 输入区域 */
.input-card {
  flex-shrink: 0;
}

/* 进度区域 */
.progress-section {
  flex-shrink: 0;
}

.progress-card {
  background: var(--card-bg);
}

.status-info {
  margin-bottom: 12px;
}

.progress-bar {
  margin-bottom: 8px;
}

.progress-details {
  text-align: right;
  font-size: 12px;
}

/* 结果摘要 - 充分利用空间 */
.results-summary {
  flex-shrink: 0;
}

.summary-card {
  background: var(--card-bg);
}

.summary-stats {
  margin-bottom: 16px;
}

.stat-item {
  text-align: center;
  padding: 12px;
  background: var(--hover-bg);
  border: 1px solid var(--card-border);
  transition: none;
}

.stat-item:hover {
  background: var(--hover-bg);
}

.stat-value {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: normal;
}

/* 状态分布 */
.status-distribution {
  margin-top: 12px;
}

.status-distribution h4 {
  margin: 0 0 8px 0;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
}

.status-items {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.status-tag {
  font-weight: normal;
  padding: 4px 8px;
  border-radius: 3px;
  font-size: 12px;
}

/* 表格区域 - 充分利用剩余空间 */
.results-table {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.results-table :deep(.el-card__body) {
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

:deep(.el-table .el-table__header-wrapper) {
  border-radius: 0;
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

/* 分页 */
.pagination-wrapper {
  padding: 12px 24px;
  border-top: 1px solid var(--card-border);
  background: var(--card-bg);
  display: flex;
  justify-content: center;
}

.pagination-wrapper :deep(.el-pagination .el-pager li) {
  min-width: 24px;
  height: 24px;
  line-height: 24px;
  font-size: 12px;
}

/* 链接样式 */
:deep(.el-link) {
  font-weight: normal;
  font-size: 13px;
}

:deep(.el-link code) {
  background: var(--hover-bg);
  padding: 1px 4px;
  border-radius: 2px;
  font-family: "Courier New", monospace;
  font-size: 12px;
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

:deep(.el-select .el-input__wrapper) {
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

:deep(.el-button-group) {
  border-radius: 3px;
}

:deep(.el-button-group .el-button) {
  border-radius: 0;
}

:deep(.el-button-group .el-button:first-child) {
  border-radius: 3px 0 0 3px;
}

:deep(.el-button-group .el-button:last-child) {
  border-radius: 0 3px 3px 0;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .page-header {
    padding: 12px 16px;
  }

  .directory-scan :deep(.el-card__header) {
    padding: 12px 16px;
  }

  .directory-scan :deep(.el-card__body) {
    padding: 16px;
  }

  .stat-item {
    padding: 8px;
  }

  .stat-value {
    font-size: 16px;
  }

  .pagination-wrapper {
    padding: 8px 16px;
  }
}

@media (max-width: 480px) {
  :deep(.el-form--inline .el-form-item) {
    display: block;
    margin-right: 0;
    margin-bottom: 12px;
  }

  :deep(.el-form--inline .el-form-item__content) {
    margin-left: 0 !important;
  }

  .summary-stats :deep(.el-col) {
    margin-bottom: 8px;
  }
}
</style>
