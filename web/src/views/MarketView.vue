<template>
  <div class="lf-container trade-page">
    <header class="trade-heading">
      <div><h1>校园二手市场</h1><p>让无人认领的物品，继续被需要。</p></div>
      <el-button @click="router.push('/trade-orders')">我的交易</el-button>
    </header>
    <div class="trade-notice"><el-icon><Connection /></el-icon><span>来自到期无人认领的拾物 · 管理员审核后上架 · 线下交付</span></div>
    <form class="trade-toolbar" @submit.prevent="page = 1; load()">
      <el-input v-model="keyword" clearable placeholder="搜索物品名称或描述" aria-label="搜索商品" />
      <el-button native-type="submit" type="primary">搜索</el-button>
      <span class="lf-muted">共 {{ total }} 件在售物品</span>
    </form>
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    <div v-loading="loading" class="trade-list-area">
      <el-empty v-if="!loading && !products.length && !error" description="暂时没有在售物品，审核上架后会出现在这里" />
      <div class="trade-grid">
        <button v-for="product in products" :key="product.id" class="trade-product" @click="open(product.id)">
          <el-image :src="fullImageUrl(product.images[0])" fit="cover" class="trade-product-image"><template #error><span>暂无图片</span></template></el-image>
          <div class="trade-product-body">
            <div class="trade-meta"><span>{{ product.category }}</span><span>已审核</span></div>
            <h2>{{ product.title }}</h2>
            <p class="trade-excerpt">{{ product.description }}</p>
            <div class="trade-product-bottom"><strong class="trade-price">¥ {{ product.price }}</strong><span class="lf-muted">拾物 #{{ product.source_found_id }}</span></div>
          </div>
        </button>
      </div>
    </div>
    <el-pagination v-if="total > 12" v-model:current-page="page" :page-size="12" :total="total" layout="prev, pager, next" @current-change="load" />
    <el-dialog v-model="detailVisible" title="物品详情" width="680px" class="trade-dialog" destroy-on-close>
      <div v-if="selected" class="trade-detail">
        <el-image class="trade-detail-image" :src="fullImageUrl(selected.images[0])" :preview-src-list="selected.images.map(fullImageUrl)" fit="contain" />
        <div class="trade-meta"><el-tag>{{ productLabels[selected.status] }}</el-tag><span>{{ selected.category }}</span></div>
        <h2>{{ selected.title }}</h2><strong class="trade-price">¥ {{ selected.price }}</strong>
        <p class="trade-description">{{ selected.description }}</p>
        <div class="trade-source">来源：拾物 #{{ selected.source_found_id }}<br>审核上架：{{ tradeDate(selected.listed_at) }}<br>交付负责人：用户 #{{ selected.seller_id }}</div>
        <p class="lf-muted">下单后先预约物品；请线下核对实物、完成交付，再确认订单完成。</p>
      </div>
      <template #footer>
        <el-button :disabled="busy" @click="report">这是我的遗失物品</el-button>
        <el-button v-if="selected?.status === 'on_sale'" type="primary" :loading="busy" :disabled="selected.seller_id === auth.userId" @click="buy">{{ selected.seller_id === auth.userId ? '这是你负责的物品' : '预约购买' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { tradeApi, productLabels, tradeDate, type Product } from '@/api/trade'
import { fullImageUrl } from '@/api/request'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const products = ref<Product[]>([])
const selected = ref<Product | null>(null)
const keyword = ref('')
const page = ref(1)
const total = ref(0)
const loading = ref(false)
const busy = ref(false)
const error = ref('')
const detailVisible = ref(false)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const result = await tradeApi.products({ keyword: keyword.value, page: page.value, page_size: 12 })
    products.value = result.items
    total.value = result.total
  } catch { error.value = '商品加载失败，请点击搜索重试。' }
  finally { loading.value = false }
}
async function open(id: number) {
  try { selected.value = await tradeApi.product(id); detailVisible.value = true }
  catch { await load() }
}
async function buy() {
  if (!selected.value) return
  try { await ElMessageBox.confirm('下单会为你预订此物品。确认在线下交付后，再完成订单。', '预约购买', { confirmButtonText: '确认预约', cancelButtonText: '再看看' }) }
  catch { return }
  busy.value = true
  try {
    await tradeApi.buy(selected.value.id)
    ElMessage.success('预约成功，请到我的交易查看订单')
    detailVisible.value = false
    await router.push('/trade-orders')
  } catch { await open(selected.value.id); await load() }
  finally { busy.value = false }
}
async function report() {
  if (!selected.value) return
  let evidence: string
  try {
    const result = await ElMessageBox.prompt('请描述独有特征及可提供的凭证（至少 10 个字符）。未成交物品将暂停交易，等待管理员核实。', '提出归属异议', {
      inputType: 'textarea', inputValidator: value => (value?.trim().length ?? 0) >= 10 || '请补充至少 10 个字符的证据说明',
      confirmButtonText: '提交核验', cancelButtonText: '取消',
    })
    evidence = result.value.trim()
  } catch { return }
  busy.value = true
  try {
    await tradeApi.report(selected.value.id, evidence)
    ElMessage.success('已提交，可在我的交易中查看核验进度')
    await open(selected.value.id)
    await load()
  } catch { await open(selected.value.id) }
  finally { busy.value = false }
}
watch(() => route.query.product, value => { if (Number(value) > 0) void open(Number(value)) })
onMounted(() => { void load(); if (Number(route.query.product) > 0) void open(Number(route.query.product)) })
</script>
