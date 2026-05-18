<template>
  <div class="vuln-storage-container">
    <el-card class="box-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <div class="left">
            <span class="title">漏洞存储管理</span>
            <el-tag type="info" size="small" effect="plain" class="count-tag">
              共 {{ total }} 条记录
            </el-tag>
          </div>
          <div class="right">
            <el-button type="primary" @click="fetchData" :loading="loading">
              <el-icon><Refresh /></el-icon> 刷新
            </el-button>
            <el-button type="success" @click="exportData">
              <el-icon><Download /></el-icon> 导出数据
            </el-button>
          </div>
        </div>
      </template>

      <!-- 筛选栏 -->
      <div class="filter-bar">
        <el-input
          v-model="filters.q"
          placeholder="搜索目标或摘要..."
          style="width: 240px"
          clearable
          @clear="fetchData"
          @keyup.enter="fetchData"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <el-select
          v-model="filters.status"
          placeholder="状态"
          clearable
          style="width: 120px"
          @change="fetchData"
        >
          <el-option label="待审核" value="pending" />
          <el-option label="已确认" value="approved" />
          <el-option label="已驳回" value="rejected" />
        </el-select>

        <el-select
          v-model="filters.data_type"
          placeholder="数据类型"
          clearable
          style="width: 140px"
          @change="fetchData"
        >
          <el-option label="漏洞扫描" value="vuln_scan" />
          <el-option label="Webshell" value="webshell" />
          <el-option label="端口扫描" value="port_scan" />
          <el-option label="子域名" value="subdomain_scan" />
          <el-option label="Whois" value="whois_query" />
          <el-option label="主机发现" value="host_discovery" />
          <el-option label="WAF检测" value="waf_detection" />
          <el-option label="技术栈" value="techstack" />
        </el-select>

        <el-date-picker
          v-model="filters.dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          style="width: 260px"
          value-format="YYYY-MM-DD"
          @change="fetchData"
        />

        <el-button @click="resetFilters">重置</el-button>
      </div>

      <!-- 数据表格 -->
      <el-table
        v-loading="loading"
        :data="tableData"
        style="width: 100%; margin-top: 16px"
        border
        stripe
      >
        <el-table-column prop="id" label="ID" width="80" align="center" />

        <el-table-column prop="target" label="目标资产" min-width="180">
          <template #default="{ row }">
            <div class="target-cell">
              <span class="target-text">{{ row.target }}</span>
              <el-tag
                v-if="row.is_private"
                type="danger"
                size="small"
                effect="dark"
                >私有</el-tag
              >
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="data_type"
          label="类型"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-tag :type="getTypeTag(row.data_type)">{{
              formatType(row.data_type)
            }}</el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="summary"
          label="摘要/描述"
          min-width="250"
          show-overflow-tooltip
        />

        <el-table-column
          prop="created_by.username"
          label="提交人"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            {{ row.created_by?.username || "-" }}
          </template>
        </el-table-column>

        <el-table-column
          prop="created_at"
          label="提交时间"
          width="170"
          align="center"
        >
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="light">
              {{ formatStatus(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="180" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row)">详情</el-button>
            <el-button
              size="small"
              type="primary"
              @click="openReview(row)"
              v-if="row.status === 'pending'"
            >
              审核
            </el-button>
            <el-button
              size="small"
              type="warning"
              @click="openReview(row)"
              v-else
              plain
            >
              复审
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 审核对话框 -->
    <el-dialog
      v-model="reviewDialog.visible"
      title="漏洞信息审核"
      width="500px"
      destroy-on-close
    >
      <el-form :model="reviewForm" label-width="80px">
        <el-form-item label="当前状态">
          <el-tag :type="getStatusType(reviewDialog.currentRow?.status)">
            {{ formatStatus(reviewDialog.currentRow?.status) }}
          </el-tag>
        </el-form-item>
        <el-form-item label="审核结果">
          <el-radio-group v-model="reviewForm.status">
            <el-radio label="approved" border>确认有效</el-radio>
            <el-radio label="rejected" border>驳回/误报</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="审核备注">
          <el-input
            v-model="reviewForm.note"
            type="textarea"
            :rows="3"
            placeholder="请输入审核意见..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="reviewDialog.visible = false">取消</el-button>
          <el-button
            type="primary"
            @click="submitReview"
            :loading="reviewDialog.submitting"
          >
            提交
          </el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 详情抽屉 -->
    <el-drawer
      v-model="detailDrawer.visible"
      title="漏洞详情"
      size="50%"
      destroy-on-close
    >
      <div v-if="detailDrawer.data" class="detail-content">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="ID">{{
            detailDrawer.data.id
          }}</el-descriptions-item>
          <el-descriptions-item label="目标">{{
            detailDrawer.data.target
          }}</el-descriptions-item>
          <el-descriptions-item label="类型">
            <el-tag :type="getTypeTag(detailDrawer.data.data_type)">{{
              formatType(detailDrawer.data.data_type)
            }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(detailDrawer.data.status)">{{
              formatStatus(detailDrawer.data.status)
            }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="提交人">{{
            detailDrawer.data.created_by?.username || "-"
          }}</el-descriptions-item>
          <el-descriptions-item label="提交时间">{{
            formatDate(detailDrawer.data.created_at)
          }}</el-descriptions-item>
          <el-descriptions-item
            label="审核人"
            v-if="detailDrawer.data.reviewed_by"
            >{{ detailDrawer.data.reviewed_by.username }}</el-descriptions-item
          >
          <el-descriptions-item
            label="审核时间"
            v-if="detailDrawer.data.reviewed_at"
            >{{
              formatDate(detailDrawer.data.reviewed_at)
            }}</el-descriptions-item
          >
          <el-descriptions-item
            label="审核备注"
            v-if="detailDrawer.data.review_note"
            >{{ detailDrawer.data.review_note }}</el-descriptions-item
          >
        </el-descriptions>

        <div class="payload-section">
          <h4>详细数据 / Payload</h4>
          <div class="code-block">
            <pre>{{ formatPayload(detailDrawer.data.payload) }}</pre>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { Search, Refresh, Download } from "@element-plus/icons-vue";
import { listData, reviewData, exportData as exportAnalystData } from "@/services/analyst";
const loading = ref(false);
const tableData = ref([]);
const total = ref(0);

const filters = reactive({
  q: "",
  status: "",
  data_type: "",
  dateRange: null,
});

const pagination = reactive({
  page: 1,
  pageSize: 20,
});

// 审核相关
const reviewDialog = reactive({
  visible: false,
  currentRow: null,
  submitting: false,
});
const reviewForm = reactive({
  status: "approved",
  note: "",
});

// 详情相关
const detailDrawer = reactive({
  visible: false,
  data: null,
});

// 辅助函数
const getTypeTag = (type) => {
  const map = {
    vuln_scan: "danger",
    webshell: "danger",
    port_scan: "",
    subdomain_scan: "success",
    whois_query: "info",
    host_discovery: "warning",
    waf_detection: "warning",
    techstack: "primary",
  };
  return map[type] || "info";
};

const formatType = (type) => {
  const map = {
    vuln_scan: "漏洞扫描",
    webshell: "Webshell",
    port_scan: "端口扫描",
    subdomain_scan: "子域名",
    whois_query: "Whois查询",
    host_discovery: "主机发现",
    waf_detection: "WAF检测",
    techstack: "技术栈",
  };
  return map[type] || type;
};

const getStatusType = (status) => {
  const map = {
    pending: "warning",
    approved: "success",
    rejected: "danger",
  };
  return map[status] || "info";
};

const formatStatus = (status) => {
  const map = {
    pending: "待审核",
    approved: "已确认",
    rejected: "已驳回",
  };
  return map[status] || status;
};

const formatDate = (isoStr) => {
  if (!isoStr) return "-";
  return new Date(isoStr).toLocaleString();
};

const formatPayload = (payload) => {
  if (!payload) return "无数据";
  if (typeof payload === "string") return payload;
  try {
    return JSON.stringify(payload, null, 2);
  } catch (e) {
    return String(payload);
  }
};
const fetchData = async () => {
  loading.value = true;
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      q: filters.q,
      status: filters.status,
      data_type: filters.data_type,
      start: filters.dateRange ? filters.dateRange[0] : undefined,
      end: filters.dateRange ? filters.dateRange[1] : undefined,
    };

    const res = await listData(params);

    if (res.code === 0 && res.data) {
      tableData.value = res.data.items;
      if (res.data.pagination) {
        total.value = res.data.pagination.total;
      } else {
        total.value = res.data.total || 0;
      }
    } else {
      tableData.value = [];
      total.value = 0;
    }
  } catch (error) {
    console.error("Fetch error:", error);
    ElMessage.error("获取数据失败");
    tableData.value = [];
  } finally {
    loading.value = false;
  }
};

const resetFilters = () => {
  filters.q = "";
  filters.status = "";
  filters.data_type = "";
  filters.dateRange = null;
  pagination.page = 1;
  fetchData();
};

const handleSizeChange = (val) => {
  pagination.pageSize = val;
  fetchData();
};

const handleCurrentChange = (val) => {
  pagination.page = val;
  fetchData();
};

// 导出
const exportData = async () => {
  try {
    const params = {
      q: filters.q,
      status: filters.status,
      data_type: filters.data_type,
      start: filters.dateRange ? filters.dateRange[0] : "",
      end: filters.dateRange ? filters.dateRange[1] : "",
    };
    const { blob, filename } = await exportAnalystData(params);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || "analyst_export.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    ElMessage.success("导出成功");
  } catch (error) {
    console.error(error);
    ElMessage.error("导出失败");
  }
};

// 详情
const viewDetail = (row) => {
  detailDrawer.data = row;
  detailDrawer.visible = true;
};

// 审核
const openReview = (row) => {
  reviewDialog.currentRow = row;
  reviewForm.status = row.status === "pending" ? "approved" : row.status;
  reviewForm.note = row.review_note || "";
  reviewDialog.visible = true;
};

const submitReview = async () => {
  if (!reviewDialog.currentRow) return;
  reviewDialog.submitting = true;
  try {
    const res = await reviewData(reviewDialog.currentRow.id, {
      status: reviewForm.status,
      note: reviewForm.note,
    });

    if (res.code === 0) {
      ElMessage.success("审核已提交");
      reviewDialog.visible = false;
      fetchData(); // 刷新列表
    } else {
      ElMessage.error(res.message || "操作失败");
    }
  } catch (error) {
    console.error(error);
    ElMessage.error("操作失败");
  } finally {
    reviewDialog.submitting = false;
  }
};

onMounted(() => {
  fetchData();
});
</script>

<style scoped>
.vuln-storage-container {
  padding: 0;
  height: 100%;
}

.box-card {
  height: 100%;
  display: flex;
  flex-direction: column;
}

:deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header .left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.card-header .title {
  font-size: 16px;
  font-weight: 600;
}

.filter-bar {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  padding-bottom: 16px;
  border-bottom: 1px solid #ebeef5;
}

.target-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.target-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pagination-container {
  margin-top: auto;
  padding-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.detail-content {
  padding: 0 20px;
}

.payload-section {
  margin-top: 24px;
}

.payload-section h4 {
  margin-bottom: 12px;
  color: #303133;
}

.code-block {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
  overflow-x: auto;
}

.code-block pre {
  margin: 0;
  font-family: monospace;
  font-size: 12px;
  color: #606266;
}
</style>
