import { reactive, ref } from "vue";

import { adminApi } from "../api";
import { useSession } from "./session";
import { useUi } from "./ui";

const runs = ref([]);
const selectedRun = ref(null);
const metrics = reactive({ service: {}, commerce: {}, ai: {} });

async function loadObservability(admin) {
  const { session } = useSession();
  const requests = [
    adminApi
      .runs(session.token)
      .then((value) => {
        runs.value = value;
      })
      .catch(() => {
        runs.value = [];
      }),
  ];
  if (admin) {
    requests.push(
      adminApi
        .serviceMetrics(session.token)
        .then((value) => {
          metrics.service = value;
        })
        .catch(() => {
          metrics.service = {};
        }),
      adminApi
        .commerceSummary(session.token)
        .then((value) => {
          metrics.commerce = value;
        })
        .catch(() => {
          metrics.commerce = {};
        }),
      adminApi
        .aiMetrics(session.token)
        .then((value) => {
          metrics.ai = value;
        })
        .catch(() => {
          metrics.ai = {};
        }),
    );
  }
  await Promise.allSettled(requests);
}

function resetSelectedRun() {
  selectedRun.value = null;
}

async function inspectRun(run) {
  const { session } = useSession();
  const { execute } = useUi();
  await execute(async () => {
    selectedRun.value = await adminApi.run(session.token, run.id);
  });
}

export function useObservability() {
  return {
    runs,
    selectedRun,
    metrics,
    loadObservability,
    resetSelectedRun,
    inspectRun,
  };
}
