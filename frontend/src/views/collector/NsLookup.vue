<template>
  <div class="nslookup-container">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>NSLookup 域名解析</span>
        </div>
      </template>

      <el-form :inline="true" :model="form" class="demo-form-inline">
        <el-form-item label="目标域名">
          <el-input
            v-model="form.target"
            placeholder="请输入域名 (e.g., example.com)"
            style="width: 300px"
          ></el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="onQuery" :loading="loading"
            >查询</el-button
          >
        </el-form-item>
      </el-form>

      <div v-if="result" class="result-area">
        <div class="result-header">
          <h3>{{ result.domain }} 的解析结果</h3>
        </div>

        <!-- CDN Detection Result -->
        <div v-if="result.cdn" class="cdn-section">
          <el-alert
            v-if="result.cdn.is_cdn"
            :title="'检测到 CDN 使用: ' + (result.cdn.provider || '未知提供商')"
            type="warning"
            show-icon
            :closable="false"
            class="cdn-alert"
          >
            <div class="cdn-details">
              <p><strong>CDN 证据:</strong></p>
              <ul>
                <li v-for="(hint, idx) in result.cdn.hints" :key="idx">
                  {{ hint }}
                </li>
              </ul>

              <div
                v-if="
                  result.cdn.real_ip_hints &&
                  result.cdn.real_ip_hints.length > 0
                "
                class="real-ip-hints"
              >
                <p><strong>真实 IP 线索 (绕过 CDN):</strong></p>
                <el-table
                  :data="result.cdn.real_ip_hints"
                  size="small"
                  border
                  style="width: 100%; margin-top: 5px"
                >
                  <el-table-column prop="host" label="来源 (子域名)" />
                  <el-table-column prop="ip" label="解析 IP" width="140" />
                  <el-table-column prop="note" label="备注" />
                </el-table>
              </div>
            </div>
          </el-alert>
          <el-alert
            v-else
            title="未检测到明显 CDN 特征 (可能是真实 IP)"
            type="success"
            show-icon
            :closable="false"
            class="cdn-alert"
          />
        </div>

        <el-table :data="result.records" border stripe style="width: 100%">
          <el-table-column prop="type" label="类型" width="100">
            <template #default="{ row }">
              <el-tag :type="getTagType(row.type)">{{ row.type }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="value" label="记录值" />
          <el-table-column prop="ttl" label="TTL" width="100" />
        </el-table>

        <el-empty
          v-if="!result.records || result.records.length === 0"
          description="未找到DNS记录"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { ElMessage } from "element-plus";
import { nslookup } from "@/services/collector";

const form = ref({
  target: "",
});
const loading = ref(false);
const result = ref(null);

const getTagType = (type) => {
  switch (type) {
    case "A":
      return "success";
    case "AAAA":
      return "success";
    case "CNAME":
      return "warning";
    case "MX":
      return "danger";
    case "NS":
      return "primary";
    case "TXT":
      return "info";
    default:
      return "";
  }
};

const onQuery = async () => {
  if (!form.value.target) {
    ElMessage.warning("请输入域名");
    return;
  }

  loading.value = true;
  result.value = null;

  try {
    const res = await nslookup(form.value.target);
    if (res.code === 0 || res.code === 200) {
      result.value = res.data;
      if (!result.value.records || result.value.records.length === 0) {
        ElMessage.info("未解析到记录");
      } else {
        ElMessage.success("解析成功");
      }
    } else {
      ElMessage.error(res.message || "查询失败");
    }
  } catch (error) {
    ElMessage.error("请求出错: " + (error.message || "未知错误"));
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.nslookup-container {
  padding: 20px;
}
.result-area {
  margin-top: 20px;
}
.result-header {
  margin-bottom: 10px;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.cdn-section {
  margin-bottom: 20px;
}
.cdn-details {
  margin-top: 10px;
}
.cdn-details ul {
  padding-left: 20px;
  margin: 5px 0;
}
.real-ip-hints {
  margin-top: 15px;
  border-top: 1px dashed #dcdfe6;
  padding-top: 10px;
}
</style>
