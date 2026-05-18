<template>
  <Layout>
    <router-view v-slot="{ Component }">
      <keep-alive>
        <component :is="Component" />
      </keep-alive>
    </router-view>
  </Layout>
</template>

<script setup>
import Layout from "./Layout.vue";
</script>
