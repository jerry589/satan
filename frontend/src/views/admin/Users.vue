<template>
  <div class="admin-users-page">
    <el-card class="filter-card" shadow="never">
      <div class="filter-row">
        <el-input
          v-model="searchQuery"
          placeholder="搜索用户名或邮箱"
          clearable
          @change="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <el-select
          v-model="roleFilter"
          placeholder="角色"
          clearable
          @change="handleFilter"
        >
          <el-option label="管理员" value="admin" />
          <el-option label="收集员" value="collector" />
          <el-option label="分析员" value="analyst" />
        </el-select>

        <el-select
          v-model="activeFilter"
          placeholder="状态"
          clearable
          @change="handleFilter"
        >
          <el-option label="启用" value="true" />
          <el-option label="禁用" value="false" />
        </el-select>

        <div class="filter-actions">
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="resetFilters">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
          <el-button type="success" @click="openCreate">
            <el-icon><Plus /></el-icon>
            新增用户
          </el-button>
          <el-button type="danger" plain @click="toggleAll(false)">
            全部禁用
          </el-button>
          <el-button type="warning" plain @click="toggleAll(true)">
            全部启用
          </el-button>
        </div>
      </div>
    </el-card>

    <el-card class="table-card">
      <el-table :data="users" style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" min-width="160" />
        <el-table-column prop="email" label="邮箱" min-width="220" />
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="getRoleType(row.role)">
              {{ getRoleLabel(row.role) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.isActive ? 'success' : 'danger'">
              {{ row.isActive ? "启用" : "禁用" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="dateJoined" label="创建时间" width="180" />
        <el-table-column prop="lastLogin" label="最近登录" width="180" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button
              size="small"
              :type="row.isActive ? 'warning' : 'success'"
              :disabled="isSelf(row)"
              @click="toggleActive(row)"
            >
              {{ row.isActive ? "禁用" : "启用" }}
            </el-button>
            <el-button
              size="small"
              type="danger"
              :disabled="isSelf(row)"
              @click="removeUser(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          background
          layout="total, sizes, prev, pager, next"
          :total="pagination.total"
          :page-size="pagination.pageSize"
          :current-page="pagination.page"
          :page-sizes="[10, 20, 50, 100]"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>
    </el-card>

    <el-dialog
      v-model="dialog.visible"
      :title="dialog.isEdit ? '编辑用户' : '新增用户'"
      width="520px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="dialog.form"
        :rules="formRules"
        label-width="90px"
      >
        <el-form-item label="用户名" prop="username">
          <el-input v-model="dialog.form.username" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="dialog.form.email" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="dialog.form.password"
            type="password"
            show-password
            :placeholder="dialog.isEdit ? '不修改请留空' : '至少8位且包含字母和数字'"
          />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select
            v-model="dialog.form.role"
            :disabled="dialog.form.id === userStore.userInfo.id"
          >
            <el-option label="管理员" value="admin" />
            <el-option label="收集员" value="collector" />
            <el-option label="分析员" value="analyst" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch
            v-model="dialog.form.isActive"
            active-text="启用"
            inactive-text="禁用"
            :disabled="dialog.form.id === userStore.userInfo.id"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="dialog.loading" @click="submitDialog"
          >保存</el-button
        >
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useUserStore } from "@/stores/user";

const userStore = useUserStore();

const backendOrigin =
  typeof import.meta !== "undefined" &&
  import.meta.env &&
  import.meta.env.VITE_BACKEND
    ? import.meta.env.VITE_BACKEND
    : "";
const base = `${backendOrigin}/api/admin/users`;

function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(";").shift();
  return "";
}

async function request(url, options = {}) {
  const { timeout = 15000, ...fetchOptions } = options;
  const token = localStorage.getItem("token") || "";
  const method = (fetchOptions.method || "GET").toUpperCase();
  const csrfToken =
    typeof document !== "undefined" && document.cookie
      ? getCookie("csrftoken")
      : "";
  const headers = {
    "Content-Type": "application/json",
    ...(fetchOptions.headers || {}),
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (csrfToken && ["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    headers["X-CSRFToken"] = csrfToken;
  }

  const withTimeout = (promise, ms = 15000) =>
    new Promise((resolve, reject) => {
      const id = setTimeout(() => reject(new Error("请求超时")), ms);
      promise
        .then((res) => {
          clearTimeout(id);
          resolve(res);
        })
        .catch((err) => {
          clearTimeout(id);
          reject(err);
        });
    });

  const res = await withTimeout(
    fetch(url, {
      credentials: "include",
      headers,
      ...fetchOptions,
    }),
    timeout
  );

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(text || `请求失败(${res.status})`);
  }

  const payload = await res.json();
  if (
    payload &&
    typeof payload === "object" &&
    Object.prototype.hasOwnProperty.call(payload, "code") &&
    payload.code !== 0
  ) {
    throw new Error(payload.message || "请求失败");
  }
  return payload;
}

const loading = ref(false);
const users = ref([]);
const searchQuery = ref("");
const roleFilter = ref("");
const activeFilter = ref("");
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
});

const dialog = reactive({
  visible: false,
  isEdit: false,
  loading: false,
  form: {
    id: null,
    username: "",
    email: "",
    password: "",
    role: "collector",
    isActive: true,
  },
});

const formRef = ref(null);

const formRules = {
  username: [
    { required: true, message: "请输入用户名", trigger: "blur" },
    { min: 3, max: 20, message: "用户名长度3-20位", trigger: "blur" },
  ],
  email: [
    { required: true, message: "请输入邮箱", trigger: "blur" },
    { type: "email", message: "请输入正确邮箱", trigger: "blur" },
  ],
  role: [{ required: true, message: "请选择角色", trigger: "change" }],
  password: [
    {
      validator: (rule, value, callback) => {
        if (dialog.isEdit && !value) return callback();
        if (!value) return callback(new Error("请输入密码"));
        const ok = value.length >= 8 && /[A-Za-z]/.test(value) && /\d/.test(value);
        if (!ok) return callback(new Error("密码至少8位且包含字母和数字"));
        callback();
      },
      trigger: "blur",
    },
  ],
};

const buildListQuery = () => {
  const params = new URLSearchParams();
  params.set("page", String(pagination.page));
  params.set("page_size", String(pagination.pageSize));
  if (searchQuery.value) params.set("q", searchQuery.value);
  if (roleFilter.value) params.set("role", roleFilter.value);
  if (activeFilter.value) params.set("active", activeFilter.value);
  return params;
};

const loadUsers = async () => {
  loading.value = true;
  try {
    const res = await request(`${base}?${buildListQuery().toString()}`, {
      method: "GET",
    });
    const data = res?.data || {};
    users.value = Array.isArray(data.items) ? data.items : [];
    pagination.total = data.total || 0;
    pagination.page = data.page || pagination.page;
    pagination.pageSize = data.pageSize || pagination.pageSize;
  } catch (e) {
    ElMessage.error(String(e?.message || e));
  } finally {
    loading.value = false;
  }
};

const handleSearch = () => {
  pagination.page = 1;
  loadUsers();
};

const handleFilter = () => {
  pagination.page = 1;
  loadUsers();
};

const resetFilters = () => {
  searchQuery.value = "";
  roleFilter.value = "";
  activeFilter.value = "";
  pagination.page = 1;
  loadUsers();
};

const handlePageChange = (page) => {
  pagination.page = page;
  loadUsers();
};

const handleSizeChange = (size) => {
  pagination.pageSize = size;
  pagination.page = 1;
  loadUsers();
};

const openCreate = () => {
  dialog.isEdit = false;
  dialog.form = {
    id: null,
    username: "",
    email: "",
    password: "",
    role: "collector",
    isActive: true,
  };
  dialog.visible = true;
};

const openEdit = (row) => {
  dialog.isEdit = true;
  dialog.form = {
    id: row.id,
    username: row.username || "",
    email: row.email || "",
    password: "",
    role: row.role || "collector",
    isActive: !!row.isActive,
  };
  dialog.visible = true;
};

const submitDialog = () => {
  if (!formRef.value) return;
  formRef.value.validate(async (valid) => {
    if (!valid) return;
    dialog.loading = true;
    try {
      if (dialog.isEdit) {
        const payload = {
          username: dialog.form.username,
          email: dialog.form.email,
          role: dialog.form.role,
          isActive: dialog.form.isActive,
        };
        if (dialog.form.password) payload.password = dialog.form.password;
        await request(`${base}/${dialog.form.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        ElMessage.success("用户已更新");
      } else {
        await request(base, {
          method: "POST",
          body: JSON.stringify({
            username: dialog.form.username,
            email: dialog.form.email,
            password: dialog.form.password,
            role: dialog.form.role,
            isActive: dialog.form.isActive,
          }),
        });
        ElMessage.success("用户已创建");
      }
      dialog.visible = false;
      await loadUsers();
    } catch (e) {
      ElMessage.error(String(e?.message || e));
    } finally {
      dialog.loading = false;
    }
  });
};

const toggleActive = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要${row.isActive ? "禁用" : "启用"}用户 ${row.username} 吗？`,
      "提示",
      {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        type: "warning",
      }
    );
    await request(`${base}/${row.id}`, {
      method: "PATCH",
      body: JSON.stringify({ isActive: !row.isActive }),
    });
    ElMessage.success("状态已更新");
    await loadUsers();
  } catch (e) {
    if (e !== "cancel") ElMessage.error(String(e?.message || e));
  }
};

const removeUser = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要删除用户 ${row.username} 吗？`, "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "warning",
    });
    await request(`${base}/${row.id}`, { method: "DELETE" });
    ElMessage.success("用户已删除");
    await loadUsers();
  } catch (e) {
    if (e !== "cancel") ElMessage.error(String(e?.message || e));
  }
};

const toggleAll = async (isActive) => {
  try {
    await ElMessageBox.confirm(
      `确定要${isActive ? "启用" : "禁用"}除当前账号外的所有用户吗？`,
      "提示",
      {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        type: "warning",
      }
    );
    await request(`${base}/disable-all`, {
      method: "POST",
      body: JSON.stringify({ isActive }),
    });
    ElMessage.success("操作已完成");
    await loadUsers();
  } catch (e) {
    if (e !== "cancel") ElMessage.error(String(e?.message || e));
  }
};

const getRoleType = (role) => {
  if (role === "admin") return "danger";
  if (role === "collector") return "success";
  if (role === "analyst") return "warning";
  return "info";
};

const getRoleLabel = (role) => {
  if (role === "admin") return "管理员";
  if (role === "collector") return "收集员";
  if (role === "analyst") return "分析员";
  return "未知";
};

const isSelf = (row) => row.id === userStore.userInfo.id;

onMounted(() => {
  loadUsers();
});
</script>

<style scoped>
.admin-users-page {
  padding: 20px;
}

.filter-card {
  margin-bottom: 16px;
}

.filter-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}

.filter-row :deep(.el-input),
.filter-row :deep(.el-select) {
  width: 220px;
}

.filter-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.table-card :deep(.el-card__body) {
  padding: 16px;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

@media (max-width: 768px) {
  .admin-users-page {
    padding: 12px;
  }
  .filter-row :deep(.el-input),
  .filter-row :deep(.el-select) {
    width: 100%;
  }
  .filter-actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
