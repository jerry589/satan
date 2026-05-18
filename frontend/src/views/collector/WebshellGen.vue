<template>
  <div class="webshell-gen-container">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>Webshell 生成器</span>
        </div>
      </template>

      <el-form :model="form" label-width="120px">
        <el-form-item label="脚本类型">
          <el-radio-group v-model="form.type" @change="handleTypeChange">
            <el-radio-button label="php">PHP</el-radio-button>
            <el-radio-button label="asp">ASP</el-radio-button>
            <el-radio-button label="aspx">ASPX</el-radio-button>
            <el-radio-button label="jsp">JSP</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="Payload变种">
          <el-select
            v-model="form.variant"
            placeholder="请选择Payload变种 (默认: Standard)"
            clearable
          >
            <el-option
              v-for="v in currentVariants"
              :key="v.value"
              :label="v.label"
              :value="v.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="连接密码">
          <el-input
            v-model="form.password"
            placeholder="请输入连接密码 (默认: cmd)"
            clearable
          >
            <template #prefix>
              <el-icon><Key /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            @click="handleGenerate"
            :loading="loading"
            :icon="Download"
          >
            生成并下载
          </el-button>
        </el-form-item>
      </el-form>

      <div v-if="result" class="result-area">
        <el-divider content-position="left">生成结果</el-divider>
        <el-input
          v-model="result.content"
          type="textarea"
          :rows="4"
          readonly
          resize="none"
        />
        <div class="download-link">
          <el-link
            type="primary"
            :href="downloadUrl"
            :download="result.filename"
          >
            点击重新下载 {{ result.filename }}
          </el-link>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from "vue";
import { generateWebshell } from "../../services/collector";
import { ElMessage } from "element-plus";
import { Download, Key } from "@element-plus/icons-vue";

const loading = ref(false);
const form = reactive({
  type: "php",
  password: "cmd",
  variant: "",
});
const result = ref(null);

const variantsMap = {
  php: [
    { label: "eval (Standard)", value: "standard" },
    { label: "assert", value: "assert" },
    { label: "system (Command Exec)", value: "system" },
    { label: "exec (Command Exec)", value: "exec" },
    { label: "passthru (Command Exec)", value: "passthru" },
    { label: "shell_exec (Command Exec)", value: "shell_exec" },
    { label: "create_function (Obfuscated)", value: "create_function" },
  ],
  asp: [
    { label: "eval (Standard)", value: "standard" },
    { label: "execute", value: "execute" },
  ],
  aspx: [
    { label: "JScript eval (Standard)", value: "standard" },
    { label: "C# Process.Start (Command Exec)", value: "process_start" },
  ],
  jsp: [
    { label: "Runtime.exec (Standard)", value: "standard" },
    { label: "ProcessBuilder", value: "process_builder" },
  ],
};

const currentVariants = computed(() => {
  return variantsMap[form.type] || [];
});

const handleTypeChange = () => {
  form.variant = "";
};

const downloadUrl = computed(() => {
  if (!result.value) return "";
  const blob = new Blob([result.value.content], { type: "text/plain" });
  return URL.createObjectURL(blob);
});

const handleGenerate = async () => {
  if (!form.type) {
    ElMessage.warning("请选择脚本类型");
    return;
  }

  loading.value = true;
  result.value = null;

  try {
    const res = await generateWebshell(form.type, form.password, form.variant);
    if (res.code === 0 && res.data) {
      result.value = res.data;
      ElMessage.success("生成成功，正在下载...");
      setTimeout(() => {
        const link = document.createElement("a");
        link.href = downloadUrl.value;
        link.download = result.value.filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      }, 100);
    } else {
      ElMessage.error(res.message || "生成失败");
    }
  } catch (error) {
    ElMessage.error(error.message || "请求出错");
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.webshell-gen-container {
  padding: 20px;
}

.box-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-area {
  margin-top: 20px;
}

.download-link {
  margin-top: 10px;
  text-align: right;
}

.el-select,
.el-input {
  width: 100%;
  max-width: 500px;
}
</style>
