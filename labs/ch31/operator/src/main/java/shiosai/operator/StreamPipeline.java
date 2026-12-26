package shiosai.operator;

import io.fabric8.kubernetes.api.model.Namespaced;
import io.fabric8.kubernetes.client.CustomResource;
import io.fabric8.kubernetes.model.annotation.Group;
import io.fabric8.kubernetes.model.annotation.Version;

/** 一つの流れ：トピックを読み、SQL で変え、トピックに書く */
@Group("shiosai.example")
@Version("v1")
public class StreamPipeline extends CustomResource<PipelineSpec, PipelineStatus> implements Namespaced {}
