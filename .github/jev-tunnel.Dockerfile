FROM alpine:3.23
RUN apk add --no-cache openssh-client-default
ENTRYPOINT ["ssh"]
