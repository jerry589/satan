<template>
  <div class="vulnerabilities-page">
    <!-- 搜索和筛选区域 -->
    <el-card class="search-card" shadow="never">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-input
            v-model="searchQuery"
            placeholder="搜索漏洞标题或ID"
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
          <el-select
            v-model="sortBy"
            placeholder="排序方式"
            @change="handleSort"
          >
            <el-option label="发现时间(最新)" value="time_desc" />
            <el-option label="发现时间(最早)" value="time_asc" />
            <el-option label="风险等级(高到低)" value="level_desc" />
            <el-option label="风险等级(低到高)" value="level_asc" />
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
          <span>漏洞信息列表</span>
          <el-button type="primary" @click="handleAdd">
            <el-icon><Plus /></el-icon>
            新增漏洞
          </el-button>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="tableData"
        style="width: 100%"
        @sort-change="handleSortChange"
      >
        <el-table-column prop="id" label="漏洞ID" width="80" />

        <el-table-column
          prop="title"
          label="漏洞标题"
          min-width="200"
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
          prop="createdAt"
          label="发现时间"
          width="180"
          sortable="custom"
        />

        <el-table-column label="操作" width="200" fixed="right" align="center">
          <template #default="scope">
            <div class="action-buttons">
              <el-button
                type="primary"
                size="small"
                @click="handleDetail(scope.row)"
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
              <el-button
                v-if="scope.row.status !== '已修复'"
                type="success"
                size="small"
                @click="handleMarkFixed(scope.row)"
              >
                修复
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
          <el-descriptions-item label="漏洞ID">
            {{ detailDrawer.data.id }}
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="getLevelType(detailDrawer.data.level)" size="small">
              {{ detailDrawer.data.level }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag
              :type="getStatusType(detailDrawer.data.status)"
              size="small"
            >
              {{ detailDrawer.data.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="发现时间" :span="2">
            {{ detailDrawer.data.createdAt }}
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

        <div
          v-if="
            detailDrawer.data.extracted && detailDrawer.data.extracted.length
          "
          class="detail-section"
        >
          <h4>提取信息</h4>
          <div
            v-for="(item, index) in detailDrawer.data.extracted"
            :key="index"
            style="margin-bottom: 5px"
          >
            <el-tag type="info" size="small">{{ item }}</el-tag>
          </div>
        </div>

        <div class="detail-section">
          <h4>修复建议</h4>
          <p>{{ detailDrawer.data.solution }}</p>
        </div>
      </div>
    </el-drawer>

    <!-- 编辑对话框 -->
    <el-dialog
      v-model="editDialog.visible"
      :title="editDialog.isAdd ? '新增漏洞' : '编辑漏洞'"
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

        <el-form-item label="风险等级" prop="level">
          <el-select
            v-model="editDialog.form.level"
            placeholder="请选择风险等级"
          >
            <el-option label="高危" value="高危" />
            <el-option label="中危" value="中危" />
            <el-option label="低危" value="低危" />
          </el-select>
        </el-form-item>

        <el-form-item label="状态" prop="status">
          <el-select v-model="editDialog.form.status" placeholder="请选择状态">
            <el-option label="待修复" value="待修复" />
            <el-option label="修复中" value="修复中" />
            <el-option label="已修复" value="已修复" />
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
import { ElMessage, ElMessageBox } from "element-plus";
import { Search, Plus } from "@element-plus/icons-vue";
import { getCollectedData } from "@/services/collector";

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
    level: "",
    status: "",
    module: "",
    description: "",
    impact: "",
    solution: "",
  },
  rules: {
    title: [{ required: true, message: "请输入漏洞标题", trigger: "blur" }],
    level: [{ required: true, message: "请选择风险等级", trigger: "change" }],
    status: [{ required: true, message: "请选择状态", trigger: "change" }],
  },
});

const editFormRef = ref(null);

// 获取风险等级标签类型
const getLevelType = (level) => {
  const typeMap = {
    高危: "danger",
    中危: "warning",
    低危: "info",
  };
  return typeMap[level] || "info";
};

// 获取状态标签类型
const getStatusType = (status) => {
  const typeMap = {
    待修复: "danger",
    修复中: "warning",
    已修复: "success",
  };
  return typeMap[status] || "info";
};

const handleDetail = (row) => {
  detailDrawer.data = row;
  detailDrawer.visible = true;
};

// 加载数据
const loadData = async () => {
  loading.value = true;
  try {
    const params = {
      page: pagination.currentPage,
      page_size: pagination.pageSize,
      type: "vuln_scan,nuclei_scan",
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
const handleSort = () => {
  pagination.currentPage = 1;
  loadData();
};

// 表格排序处理
const handleSortChange = ({ prop, order }) => {
  if (prop === "discoveredAt") {
    sortBy.value = order === "ascending" ? "time_asc" : "time_desc";
    loadData();
  }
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

// 新增
const handleAdd = () => {
  editDialog.isAdd = true;
  editDialog.form = {
    id: "",
    title: "",
    level: "",
    status: "",
    module: "",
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
  ElMessageBox.confirm("确认删除该漏洞记录吗？", "提示", {
    type: "warning",
  })
    .then(() => {
      ElMessage.success("删除成功 (暂未连接后端)");
      loadData();
    })
    .catch(() => {});
};

// 标记已修复
const handleMarkFixed = async (row) => {
  try {
    await ElMessageBox.confirm("确定要标记此漏洞为已修复吗？", "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "warning",
    });
    ElMessage.success("标记成功 (暂未连接后端)");
    loadData();
  } catch (error) {
    // 用户取消
  }
};

onMounted(() => {
  loadData();
});
</script>

<style scoped>
.vulnerabilities-page {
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

/* 操作按钮样式 */
.action-buttons {
  display: flex;
  gap: 6px;
  justify-content: center;
  align-items: center;
  flex-wrap: nowrap;
  min-height: 32px;
}

.action-buttons .el-button {
  margin: 0;
  flex-shrink: 0;
  white-space: nowrap;
  min-width: auto;
}

/* 表格单元格样式优化 */
.el-table .el-table__cell {
  padding: 12px 8px;
}

/* 标签样式优化 */
.el-table .el-tag {
  margin: 0;
  font-weight: 500;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .search-card .el-row .el-col {
    margin-bottom: 10px;
  }

  .el-table .el-table__cell {
    padding: 8px 4px;
  }

  .action-buttons {
    flex-direction: column;
    gap: 4px;
    align-items: stretch;
  }

  .action-buttons .el-button {
    width: 100%;
    margin: 0;
  }
}
</style>
