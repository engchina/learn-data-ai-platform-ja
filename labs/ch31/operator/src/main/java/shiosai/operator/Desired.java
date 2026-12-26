package shiosai.operator;

import io.fabric8.kubernetes.api.model.ConfigMap;
import io.fabric8.kubernetes.api.model.ConfigMapBuilder;
import io.fabric8.kubernetes.api.model.GenericKubernetesResource;
import io.fabric8.kubernetes.client.utils.Serialization;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/** 宣言から、あるべきトピック、SQL、Flink のジョブを組み立てる。クラスターには触らない */
class Desired {
    static final String OWNER = "shiosai.example/pipeline", OWNER_NS = "shiosai.example/pipeline-namespace";
    static final String LABEL = "app.kubernetes.io/managed-by", LABEL_VALUE = "pipeline-operator";

    /** トピック。Kafka の名前空間に置くので、持ち主は、注釈に書く（ownerReferences は、名前空間をまたげない） */
    static GenericKubernetesResource topic(StreamPipeline p) {
        PipelineSpec.Output out = p.getSpec().output;
        return template("topic.yaml", Map.of(
                "TOPIC", out.topic, "PARTITIONS", "" + out.partitions,
                "NAME", p.getMetadata().getName(), "NAMESPACE", p.getMetadata().getNamespace()));
    }

    static ConfigMap sql(StreamPipeline p) {
        ConfigMap c = new ConfigMapBuilder().withNewMetadata()
                .withName(p.getMetadata().getName() + "-sql").withNamespace(p.getMetadata().getNamespace())
                .addToLabels(LABEL, LABEL_VALUE).endMetadata()
                .addToData("pipeline.sql", sqlText(p)).build();
        c.addOwnerReference(p);
        return c;
    }

    static GenericKubernetesResource job(StreamPipeline p) {
        GenericKubernetesResource j = template("job.yaml", Map.of(
                "NAME", p.getMetadata().getName(), "NAMESPACE", p.getMetadata().getNamespace(),
                "PARALLELISM", "" + p.getSpec().parallelism,
                // SQL が変わったら、この値も変わる。すると、Flink のオペレーターが、ジョブを入れ替える
                "SQL_HASH", Integer.toHexString(sqlText(p).hashCode())));
        j.addOwnerReference(p);
        return j;
    }

    static String sqlText(StreamPipeline p) {
        PipelineSpec s = p.getSpec();
        return text("pipeline.sql", Map.of(
                "NAME", p.getMetadata().getName(),
                "IN_TOPIC", s.input.topic, "IN_COLUMNS", columns(s.input.columns),
                "OUT_TOPIC", s.output.topic, "OUT_COLUMNS", columns(s.output.columns),
                "KEY", s.output.key.stream().map(k -> "`" + k + "`").collect(Collectors.joining(", ")),
                "QUERY", s.query.strip().replaceAll(";$", "")));
    }

    /** 列の名前を `…` で囲む。views のような予約語でも、列の名前に使えるように */
    private static String columns(List<String> columns) {
        return columns.stream().map(c -> c.replaceFirst("^(\\S+)", "`$1`")).collect(Collectors.joining(", "));
    }

    private static GenericKubernetesResource template(String file, Map<String, String> values) {
        return Serialization.unmarshal(text(file, values), GenericKubernetesResource.class);
    }

    private static String text(String file, Map<String, String> values) {
        try (var in = Desired.class.getResourceAsStream("/" + file)) {
            String t = new String(in.readAllBytes(), StandardCharsets.UTF_8);
            for (var v : values.entrySet()) {
                t = t.replace("@" + v.getKey() + "@", v.getValue());
            }
            return t;
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
