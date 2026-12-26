package shiosai.operator;

import io.fabric8.crd.generator.annotation.PrinterColumn;

/** オペレーターが書く、いまの状態 */
public class PipelineStatus {
    /** どの版の宣言まで見たか */
    public Long observedGeneration;
    @PrinterColumn(name = "Topic")
    public String topic;
    @PrinterColumn(name = "Job")
    public String job;
    public String message;
}
