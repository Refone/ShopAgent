import { ref } from "vue";

const error = ref("");
const notice = ref("");
const loading = ref(false);

export function useUi() {
  return { error, notice, loading };
}
