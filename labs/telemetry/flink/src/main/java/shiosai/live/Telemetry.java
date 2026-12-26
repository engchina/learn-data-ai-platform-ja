package shiosai.live;

import io.opentelemetry.api.OpenTelemetry;
import io.opentelemetry.sdk.autoconfigure.AutoConfiguredOpenTelemetrySdk;

/** 送り先と名前は、環境変数 OTEL_… から読む。TaskManager ごとに一つだけ作る */
class Telemetry {
    private static OpenTelemetry sdk;

    static synchronized OpenTelemetry get() {
        if (sdk == null) {
            sdk = AutoConfiguredOpenTelemetrySdk.builder().build().getOpenTelemetrySdk();
        }
        return sdk;
    }
}
