package com.posjarvis.backend.web;

public class ApiException extends RuntimeException {

    private final int status;

    public ApiException(int status, String detail) {
        super(detail);
        this.status = status;
    }

    public int status() {
        return status;
    }

    public String detail() {
        return getMessage();
    }

    public static ApiException invalid(String label, String reason) {
        return new ApiException(422, "Datos inválidos: " + label + " " + reason);
    }

    public static ApiException invalid(String fullDetail) {
        return new ApiException(422, fullDetail);
    }

    public static ApiException notFound(String detail) {
        return new ApiException(404, detail);
    }

    public static ApiException conflict(String detail) {
        return new ApiException(409, detail);
    }
}
