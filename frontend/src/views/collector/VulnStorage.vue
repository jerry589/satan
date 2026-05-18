<template>
  <div class="collector-vuln-storage-page">
    <!-- 搜索和筛选区域 -->
    <el-card class="search-card" shadow="never">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-input
            v-model="searchQuery"
            placeholder="搜索漏洞标题或目标"
            clearable
            @change="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-col>

        <el-col :span="4">
          <el-select
            v-model="levelFilter"
            placeholder="风险等级"
            clearable
            @change="handleFilter"
          >
            <el-option label="高危" value="高危" />
            <el-option label="中危" value="中危" />
            <el-option label="低危" value="低危" />
          </el-select>
        </el-col>

        <el-col :span="4">
          <el-select
            v-model="statusFilter"
            placeholder="状态"
            clearable
            @change="handleFilter"
          >
            <el-option label="待修复" value="待修复" />
            <el-option label="修复中" value="修复中" />
            <el-option label="已修复" value="已修复" />
          </el-select>
        </el-col>

        <el-col :span="4">
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- 数据表格 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>漏洞存储列表</span>
          <div style="display: flex; gap: 8px">
            <el-button type="success" @click="handleExport">
              <el-icon><Download /></el-icon>
              导出Excel
            </el-button>
            <el-button type="primary" @click="handleAdd">
              <el-icon><Upload /></el-icon>
              上传漏洞
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="tableData"
        style="width: 100%"
        @sort-change="handleSortChange"
      >
        <el-table-column prop="id" label="ID" width="80" />

        <el-table-column
          prop="title"
          label="漏洞标题"
          min-width="200"
          show-overflow-tooltip
        />

        <el-table-column
          prop="target"
          label="目标地址"
          min-width="180"
          show-overflow-tooltip
        />

        <el-table-column
          prop="level"
          label="风险等级"
          width="100"
          align="center"
        >
          <template #default="scope">
            <el-tag :type="getLevelType(scope.row.level)" size="small">
              {{ scope.row.level }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="scope">
            <el-tag :type="getStatusType(scope.row.status)" size="small">
              {{ scope.row.status }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="discoveredAt"
          label="发现时间"
          width="180"
          sortable="custom"
        />

        <el-table-column label="操作" width="180" fixed="right" align="center">
          <template #default="scope">
            <div class="action-buttons">
              <el-button
                type="primary"
                size="small"
                @click="handleView(scope.row)"
              >
                详情
              </el-button>
              <el-button
                type="warning"
                size="small"
                @click="handleEdit(scope.row)"
              >
                编辑
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.currentPage"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="pagination.total"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 查看详情抽屉 -->
    <el-drawer v-model="detailDrawer.visible" title="漏洞详情" :size="600">
      <div v-if="detailDrawer.data" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="ID">
            {{ detailDrawer.data.id }}
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="getLevelType(detailDrawer.data.level)" size="small">
              {{ detailDrawer.data.level }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="目标地址" :span="2">
            {{ detailDrawer.data.target }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag
              :type="getStatusType(detailDrawer.data.status)"
              size="small"
            >
              {{ detailDrawer.data.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="发现时间">
            {{ detailDrawer.data.discoveredAt }}
          </el-descriptions-item>
          <el-descriptions-item label="漏洞标题" :span="2">
            {{ detailDrawer.data.title }}
          </el-descriptions-item>
        </el-descriptions>

        <div class="detail-section">
          <h4>漏洞描述</h4>
          <p>{{ detailDrawer.data.description }}</p>
        </div>

        <div class="detail-section">
          <h4>影响范围</h4>
          <p>{{ detailDrawer.data.impact }}</p>
        </div>

        <div class="detail-section">
          <h4>修复建议</h4>
          <p>{{ detailDrawer.data.solution }}</p>
        </div>
      </div>
    </el-drawer>

    <el-dialog v-model="exportDialog.visible" title="导出漏洞数据" width="520px">
      <el-form label-width="110px">
        <el-form-item label="导出范围">
          <el-select v-model="exportDialog.scope" style="width: 100%">
            <el-option label="指定网站导出" value="target" />
            <el-option label="当前筛选全部导出" value="all" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="exportDialog.scope === 'target'" label="目标网站">
          <el-input
            v-model="exportDialog.target"
            placeholder="例如：platform.eilo.tech 或 https://platform.eilo.tech/"
            clearable
          />
        </el-form-item>
        <el-form-item label="导出方式">
          <el-select v-model="exportDialog.mode" style="width: 100%">
            <el-option label="同编号去重导出（推荐）" value="dedupe" />
            <el-option label="全量明细导出（不去重）" value="full" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="exportDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleConfirmExport">开始导出</el-button>
      </template>
    </el-dialog>

    <!-- 编辑/上传对话框 -->
    <el-dialog
      v-model="editDialog.visible"
      :title="editDialog.isAdd ? '上传漏洞' : '编辑漏洞'"
      width="600px"
    >
      <el-form
        ref="editFormRef"
        :model="editDialog.form"
        :rules="editDialog.rules"
        label-width="100px"
      >
        <el-form-item label="漏洞标题" prop="title">
          <el-input
            v-model="editDialog.form.title"
            placeholder="请输入漏洞标题"
          />
        </el-form-item>

        <el-form-item label="目标地址" prop="target">
          <el-input
            v-model="editDialog.form.target"
            placeholder="请输入目标URL或IP"
          />
        </el-form-item>

        <el-form-item label="风险等级" prop="level">
          <el-select
            v-model="editDialog.form.level"
            placeholder="请选择风险等级"
            style="width: 100%"
          >
            <el-option label="高危" value="高危" />
            <el-option label="中危" value="中危" />
            <el-option label="低危" value="低危" />
          </el-select>
        </el-form-item>

        <el-form-item label="漏洞描述" prop="description">
          <el-input
            v-model="editDialog.form.description"
            type="textarea"
            :rows="4"
            placeholder="请输入漏洞描述"
          />
        </el-form-item>

        <el-form-item label="影响范围" prop="impact">
          <el-input
            v-model="editDialog.form.impact"
            type="textarea"
            :rows="3"
            placeholder="请输入影响范围"
          />
        </el-form-item>

        <el-form-item label="修复建议" prop="solution">
          <el-input
            v-model="editDialog.form.solution"
            type="textarea"
            :rows="3"
            placeholder="请输入修复建议"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="editDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { Search, Upload, Download } from "@element-plus/icons-vue";
import { getCollectedData, exportCollectorVulns } from "@/services/collector";

// 搜索和筛选
const searchQuery = ref("");
const levelFilter = ref("");
const statusFilter = ref("");
const sortBy = ref("time_desc");

// 表格数据
const loading = ref(false);
const tableData = ref([]);

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 20,
  total: 0,
});

// 详情抽屉
const detailDrawer = reactive({
  visible: false,
  data: null,
});

// 编辑对话框
const editDialog = reactive({
  visible: false,
  isAdd: false,
  form: {
    id: "",
    title: "",
    target: "",
    level: "",
    status: "待修复",
    description: "",
    impact: "",
    solution: "",
  },
  rules: {
    title: [{ required: true, message: "请输入漏洞标题", trigger: "blur" }],
    target: [{ required: true, message: "请输入目标地址", trigger: "blur" }],
    level: [{ required: true, message: "请选择风险等级", trigger: "change" }],
    description: [
      { required: true, message: "请输入漏洞描述", trigger: "blur" },
    ],
  },
});

const editFormRef = ref(null);

const exportDialog = reactive({
  visible: false,
  scope: "target",
  target: "",
  mode: "dedupe",
});

// 获取风险等级标签类型
const getLevelType = (level) => {
  const typeMap = {
    critical: "danger",
    high: "danger",
    medium: "warning",
    low: "info",
    info: "info",
    高危: "danger",
    中危: "warning",
    低危: "info",
  };
  return typeMap[level?.toLowerCase()] || typeMap[level] || "info";
};

// 获取状态标签类型
const getStatusType = (status) => {
  const typeMap = {
    pending: "danger",
    approved: "success",
    rejected: "info",
    待修复: "danger",
    修复中: "warning",
    已修复: "success",
  };
  return typeMap[status] || "info";
};

// 加载数据
const loadData = async () => {
  loading.value = true;
  try {
    const params = {
      page: pagination.currentPage,
      page_size: pagination.pageSize,
      type: "vuln_scan,nuclei_scan", // 筛选漏洞扫描数据
      search: searchQuery.value,
      level: levelFilter.value,
      status: statusFilter.value,
    };

    const res = await getCollectedData(params);
    if (res.code === 0 && res.data) {
      tableData.value = res.data.items;
      pagination.total = res.data.total;
    } else {
      tableData.value = [];
      pagination.total = 0;
    }
  } catch (error) {
    console.error("Failed to load data:", error);
    ElMessage.error("加载数据失败");
    tableData.value = [];
  } finally {
    loading.value = false;
  }
};

// 搜索处理
const handleSearch = () => {
  pagination.currentPage = 1;
  loadData();
};

// 筛选处理
const handleFilter = () => {
  pagination.currentPage = 1;
  loadData();
};

// 排序处理
const handleSortChange = ({ prop, order }) => {
  // 目前后端默认按时间倒序，暂不支持自定义排序参数，后续可扩展
  console.log("Sort changed:", prop, order);
};

// 分页处理
const handleSizeChange = (val) => {
  pagination.pageSize = val;
  pagination.currentPage = 1;
  loadData();
};

const handleCurrentChange = (val) => {
  pagination.currentPage = val;
  loadData();
};

// 查看详情
const handleView = (row) => {
  detailDrawer.data = row;
  detailDrawer.visible = true;
};

// 编辑
const handleEdit = (row) => {
  editDialog.isAdd = false;
  editDialog.form = { ...row };
  editDialog.visible = true;
};

// 上传/新增
const handleAdd = () => {
  editDialog.isAdd = true;
  editDialog.form = {
    id: "",
    title: "",
    target: "",
    level: "",
    status: "待修复",
    description: "",
    impact: "",
    solution: "",
  };
  editDialog.visible = true;
};

// 保存
const handleSave = async () => {
  if (!editFormRef.value) return;
  await editFormRef.value.validate();
  ElMessage.success("保存成功 (暂未连接后端)");
  editDialog.visible = false;
  loadData();
};

const handleDelete = (row) => {
  ElMessage.success("删除成功 (暂未连接后端)");
};

const handleExport = async () => {
  exportDialog.scope = "target";
  exportDialog.target = searchQuery.value || "";
  exportDialog.mode = "dedupe";
  exportDialog.visible = true;
};

const handleConfirmExport = async () => {
  try {
    if (exportDialog.scope === "target" && !String(exportDialog.target || "").trim()) {
      ElMessage.warning("请选择按网站导出时，请输入目标网站");
      return;
    }

    const params = {
      target: exportDialog.scope === "all" ? "" : String(exportDialog.target).trim(),
      search: searchQuery.value,
      level: levelFilter.value,
      status: statusFilter.value,
      dedupe: exportDialog.mode === "dedupe" ? 1 : 0,
    };
    const { blob, filename } = await exportCollectorVulns(params);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || "vuln_export.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    exportDialog.visible = false;
    ElMessage.success("导出成功");
  } catch (error) {
    console.error("导出失败:", error);
    ElMessage.error("导出失败");
  }
};

onMounted(() => {
  loadData();
});
</script>

<style scoped>
.collector-vuln-storage-page {
  padding: 0;
}

.search-card {
  margin-bottom: 16px;
}

.search-card .el-card__body {
  padding: 20px;
}

.table-card .card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.detail-content {
  padding: 0;
}

.detail-section {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.detail-section h4 {
  margin: 0 0 12px 0;
  color: var(--text-primary);
  font-size: 16px;
  font-weight: 600;
}

.detail-section p {
  margin: 0;
  color: var(--text-primary);
  line-height: 1.6;
}

.action-buttons {
  display: flex;
  gap: 6px;
  justify-content: center;
  align-items: center;
}

@media (max-width: 768px) {
  .search-card .el-row .el-col {
    margin-bottom: 10px;
  }

  .action-buttons {
    flex-direction: column;
    gap: 4px;
  }

  .action-buttons .el-button {
    width: 100%;
    margin: 0;
  }
}
</style>
