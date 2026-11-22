export interface ProcessInfo {
  name: string;
  description: string;
  file_extensions: string[];
}

export type MethodStatus = "requested" | "in_progress" | "validated" | "rejected" | "hidden";

export interface MethodInfo {
  name: string;
  processes: ProcessInfo[];
  has_parameters: boolean;
  has_description: boolean;
  status: MethodStatus;
  etherpad_url?: string;
  requested_by?: string;
}

export interface ProgressEvent {
  type: "progress" | "log" | "file_start" | "file_complete" | "done" | "error";
  current?: number;
  total?: number;
  message?: string;
  filename?: string;
  success?: boolean;
  results?: Record<string, ProcessResultItem[]>;
}

export interface ProcessResultItem {
  input_file: string;
  success: boolean;
  output_file?: string;
  error_message?: string;
}

export interface ParameterSchema {
  [key: string]: {
    type: string;
    default: number;
    label: string;
    min?: number;
  };
}
